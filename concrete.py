import json
import shutil

from prepare import ROOT

SOURCE = "https://www.fhwa.dot.gov/pavement/ta504030.pdf"
TEXT = """These workers spent the entire morning making this concrete perfectly smooth.
Then this guy showed up... and started cutting it apart.
The new guy had just one question.
Do we get paid twice if we break it first?
Funny thing is, if nobody touches that concrete, it might actually crack all by itself.
And the problem starts with something you can't even see.
As concrete loses moisture, it shrinks. Just a little.
But imagine thousands of tiny hands pulling on a giant slab from different directions,
while the ground underneath holds it back.
Eventually, something has to give.
Congratulations. Your beautiful new road now has a lightning bolt running through it.
So engineers give the concrete a little hint about where to break.
They cut a shallow groove across the surface.
That creates a weaker section.
And when the concrete shrinks, a crack is more likely to form directly underneath it.
From above, all you see is a perfectly straight line.
Underneath? There's a crack hiding in plain sight.
Turns out, sometimes the smartest way to deal with a problem... is to tell it exactly where to happen."""
SHOTS = 'finish saw reaction question warning zoom shrink tension ground stress fracture rewind groove section split above below lunch'.split()


def install(folder, brand):
    shutil.copyfile(ROOT/'concrete.js',folder/'src/shots.js')
    cap = folder/'src/core/captions.js'
    code = cap.read_text('utf8').replace('size: 88','size: 76').replace("ctx.fillStyle = '#FFFFFF'", "ctx.fillStyle = /crack|shrink|break|twice|weaker|lightning|groove|underneath/i.test(text)?'#ffe258':'#ffffff'")
    cap.write_text(code,'utf8')
    data = dict(title="Why Workers Cut Perfectly Good Concrete",brand=brand,
                voice="am_fenrir",music="none",source=SOURCE,
                lines=[dict(text=t,shot=k) for t,k in zip(TEXT.splitlines(),SHOTS)])
    (folder/'script.json').write_text(json.dumps(data),encoding='utf8')
