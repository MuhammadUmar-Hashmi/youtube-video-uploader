"""Mix supplied PCM assets with speech-driven gain reduction."""
import json
import subprocess
import wave
import numpy as np

def mix(folder):
    def read(name):
        raw = subprocess.check_output(['ffmpeg','-v','error','-i',str(folder/name),'-ac','1','-ar','24000','-f','f32le','-'])
        x=np.frombuffer(raw,np.float32)
        if not len(x) or x.std()<.0003:
            raise ValueError('Silent audio asset: '+name)
        return x
    def level(x,db):
        return x*(10**(db/20)/max(.0001,x.std()))
    prefs=json.loads((folder/'audio.json').read_text())
    voice=level(read('data/narration.wav'),-18)
    bed=read('music.wav')
    if len(bed)<len(voice)-2400:
        raise ValueError('Music must cover the full recording.')
    bed=level(np.pad(bed[:len(voice)],(0,max(0,len(voice)-len(bed)))),prefs['music'])
    idx=np.arange(len(voice))/24000
    activity=np.array([np.max(abs(x))>.035 for x in np.array_split(voice,max(1,len(voice)//1200))])
    duck=np.convolve(np.pad(activity.astype(float),6),np.ones(13)/13,'valid')
    bed*=np.interp(idx,np.arange(len(duck))*.05,1-.61*duck)
    if prefs.get('concrete'):
        bed*=np.interp(idx,[38.7,39.1,40.1,41.4],[1,0,0,1])
    bed*=np.clip(idx[-1]-idx,0,1)
    if bed.std()>.39*voice.std():
        raise ValueError('Music too loud for narration.')
    out=voice+bed
    fx=read('effects.wav')
    for t,start,end,gain in prefs['cues']:
        clip=fx[int(start*24000):int(end*24000)]
        pos=int(t*24000)
        if not len(clip) or pos<0 or pos+len(clip)>len(out):
            raise ValueError('Check effect timing.')
        fade=np.minimum(np.arange(len(clip)),np.arange(len(clip))[::-1])
        out[pos:pos+len(clip)]+=level(clip,prefs['effects']+gain)*np.clip(fade/600,0,1)
    with wave.open(str(folder/'data/mix.wav'),'wb') as f:
        f.setparams((1,2,24000,0,'NONE','NONE'))
        f.writeframes((np.tanh(out*1.34)*31200).astype('<i2').tobytes())
