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


def connect(home):
    path = home / "client_secret.json"
    if not path.exists():
        raise ValueError("Save your Desktop OAuth JSON as .studio/client_secret.json first.")
    flow = InstalledAppFlow.from_client_secrets_file(str(path), SCOPES)
    creds = flow.run_local_server(host="127.0.0.1", port=0, timeout_seconds=240,
                                  authorization_prompt_message="", prompt="consent")
    info = channel(service(creds))
    payload = dict(token=json.loads(creds.to_json()), id=info["id"],
                   title=info["snippet"]["title"])
    temp = home / "account.tmp"
    temp.write_text(json.dumps(payload), encoding="utf8")
    temp.replace(home / "account.json")


def upload(home, movie, row, progress):
    account = json.loads((home / "account.json").read_text(encoding="utf8"))
    api = service(Credentials.from_authorized_user_info(account["token"], SCOPES))
    if channel(api)["id"] != row["owner"]:
        raise ValueError("Channel changed. Review your selection again.")
    status = dict(privacyStatus="private", selfDeclaredMadeForKids=bool(row["kids"]),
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
