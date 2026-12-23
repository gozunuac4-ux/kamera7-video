import sys,json
from supertonic import TTS
tts=TTS(auto_download=True); st=tts.get_voice_style(voice_name="M5")
L=json.load(open(sys.argv[1]))
for name,text in L:
    wav,d=tts.synthesize(text,voice_style=st,lang="tr")
    tts.save_audio(wav,f"/tmp/v/{name}.wav"); print(name,round(float(d[0]),2),text)
