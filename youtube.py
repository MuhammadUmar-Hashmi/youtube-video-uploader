"""Desktop OAuth. Only the local worker reads the credentials."""
import json
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube.readonly"]


def service(creds):
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def channel(api):
    channels = api.channels().list(part="snippet", mine=True).execute()["items"]
    if not channels:
        raise ValueError("Create a YouTube channel first, then reconnect.")
    return channels[0]


EDIT = "https://www.googleapis.com/auth/youtube.force-ssl"


def connect(home, editing=False):
    path = home / "client_secret.json"
    if not path.exists():
        raise ValueError("Save your Desktop OAuth JSON as .studio/client_secret.json first.")
    wanted = SCOPES + ([EDIT] if editing else [])
    flow = InstalledAppFlow.from_client_secrets_file(str(path), wanted)
    creds = flow.run_local_server(host="127.0.0.1", port=0, timeout_seconds=240,
                                  authorization_prompt_message="", prompt="consent")
    if not creds.has_scopes(wanted) or not creds.refresh_token:
        raise ValueError("Missing permissions")
    info = channel(service(creds))
    if editing and info["id"] != json.loads((home / "account.json").read_text())["id"]:
        raise ValueError("Wrong channel")
    payload = dict(token=json.loads(creds.to_json()), id=info["id"],
                   title=info["snippet"]["title"])
    temp = home / "account.tmp"
    temp.write_text(json.dumps(payload), encoding="utf8")
    temp.replace(home / "account.json")


def upload(home, movie, row, progress):
    account = json.loads((home / "account.json").read_text(encoding="utf8"))
    api = service(Credentials.from_authorized_user_info(account["token"]))
    if channel(api)["id"] != row["owner"]:
        raise ValueError("Channel changed. Review your selection again.")
    status = dict(privacyStatus="public" if row.get("visibility") == "public" and not row["publish"] else "private", selfDeclaredMadeForKids=bool(row["kids"]),
                  containsSyntheticMedia=bool(row["synthetic"]))
    if row["publish"]:
        status["publishAt"] = row["publish"]
    snippet = dict(title=row["title"], description=row["description"], categoryId="27")
    request = api.videos().insert(part="snippet,status", notifySubscribers=False,
        body=dict(snippet=snippet, status=status),
        media_body=MediaFileUpload(str(movie), mimetype="video/mp4",
                                   chunksize=8*1024*1024, resumable=True))
    response = None
    while response is None:
        part, response = request.next_chunk(num_retries=3)
        if part:
            progress(f"Uploading {part.progress():.0%}")
    return response["id"], response.get("status", {}).get("publishAt")


def edit(home, row, title, description, mode, when):
    account = json.loads((home / "account.json").read_text(encoding="utf8"))
    creds = Credentials.from_authorized_user_info(account["token"])
    if not creds.has_scopes([EDIT]):
        raise ValueError("Enable editing in the account menu first.")
    api = service(creds)
    video = row["video"]
    items = api.videos().list(part="snippet,status", id=video).execute()["items"]
    if not items or items[0]["snippet"]["channelId"] != row["owner"]:
        raise ValueError("The video is missing or belongs to another channel.")
    current = items[0]
    body = {"id": video}
    snippet = current["snippet"]
    changes = {}
    for field, value in (("title", title), ("description", description)):
        if value != row[field]:
            if snippet.get(field, "") != row[field]:
                raise ValueError("Details changed on YouTube. Check Studio before overwriting.")
            changes[field] = value
    if changes:
        body["snippet"] = {k: snippet[k] for k in
                           ("title","description","tags","categoryId","defaultLanguage") if k in snippet}
        body["snippet"].update(changes)
    if mode != "keep":
        status = current["status"]
        body["status"] = {k: status[k] for k in
                          ("license","embeddable","publicStatsViewable","selfDeclaredMadeForKids",
                           "containsSyntheticMedia") if k in status}
        body["status"]["privacyStatus"] = "private" if when else mode
        if when:
            body["status"]["publishAt"] = when
    parts = ",".join(k for k in body if k != "id")
    if not parts:
        raise ValueError("No changes selected.")
    api.videos().update(part=parts, body=body).execute()
    return api.videos().list(part="snippet,status",id=video).execute()["items"][0]
