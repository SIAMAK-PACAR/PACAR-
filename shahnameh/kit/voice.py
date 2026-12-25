"""Run in eps/epNN. lines.json -> build/voice.wav, build/timing.json, and speech-check text.
Bad pronunciation: read the printed phonemes, add ("wrong","right") to R (shared by all episodes)."""
import os;K=os.path.dirname(os.path.abspath(__file__))+"/models/";os.makedirs("build",exist_ok=True)
from piper import PiperVoice, SynthesisConfig
import json,numpy as np,soundfile as sf,librosa,glob
import sherpa_onnx as s
t=PiperVoice.load(K+'vits-piper-fa_IR-ganji-medium/fa_IR-ganji-medium.onnx');sr=t.config.sample_rate
R=[("mikˈeʃ","mikeʃˈeː"),("ˈɑxarˌih","ɑxarˈijeː"),("dʒˈavnhˈɑst","dʒavuːnhˈɑst"),("dʒˈavni","dʒavuːnˈi"),("dʒˈavn","dʒavˈuːn"),("ʃˈɑhzˈɑdeːjˈeː","ʃɑhzɑdˈejˌe"),("ˈeːblis","eblˈis"),("ferˈejduːn","ferejdˈuːn"),("xoʃˈamaztˈar","xoʃmazetˈar"),("vˈa ","va "),("pˌiʃabˈande","piʃbˈande"),("dˈɑʃatˌam","dˈɑʃtam"),("kˈɑveːjˈeː","kɑvejˌe"),("ˈaːmˈɑ","ammˈɑ"),("borˈidan","boridˈan"),("jˈeki","jekˈi"),("ʃˈekast","ʃekˈast"),("kˈeʃid","keʃˈid"),("bˌuːsidˈane","buːsidˈane"),("sˈimorq1","simˈorq1"),("ˈoːftˈɑdan","oftɑdˈan"),("ˈaːz ˈuːn","az ˈuːn"),("pˈezeʃk","pezˈeʃk"),("ˈɑʃpaz","ɑʃpˈaz"),("dˈɑr ","dar "),(" beː "," be "),("hˈitʃkˈas dʒˈorat nˈakard","hitʃkˈas dʒorʔˈat nˈakard"),("bˈeɡ.","bˈeɡe."),("ˈɑrezˌuːj fˈarzand","ɑrezuːjˌe farzˈand"),("pˈuːʃvand","puːʃˈuːnd"),("ˈuːmad","uːmˈad"),("ɡˈozaʃt","ɡozˈaʃt"),("rˈesuːnd","resˈuːnd"),("xˈorʃid","xorʃˈid"),("sˈefid","sefˈid"),("tˈarsid","tarsˈid"),("dˈastuːr","dastˈuːr"),("mˈardom","mardˈom"),("nˈoːzɑd","noːzˈɑd"),("hˈafteː","haftˈe"),("ˈiːrɑn","iːrˈɑn"),("bˈozorɡ","bozˈorɡ"),("ˈɑsemˌuːn","ɑsemˈuːn"),("ɡˈerih","ɡerjˈe"),("sˈɑjeiː","sɑjeʔˈiː"),("nˈɑɡahˈɑn","nɑɡahˈɑn"),("dʒˈuːdʒeːhˈɑ","dʒuːdʒehˈɑ"),("lˈuːneː","luːnˈe"),("sˈɑlhɑ","sɑlhˈɑ"),("nirˈuːmand","niruːmˈand"),("dˈiɡeː","diɡˈe"),("ˈaːɡ ","ˈaɡe "),("mˈuːj sefˈid","mˌuːje sefˈid"),("ˈaːlborz","albˈorz"),("ˈɑtiʃˌeʃ","ɑtˈiʃeʃ"),("bˈaq1al","baq1ˈal"),("rˈostam","rostˈam"),("ruːdˈɑbeː","ruːdɑbˈe"),("zˈendeːˈast","zendˈast"),("vˈaq1ti","vaq1tˈi"),("xˈatar","xatˈar"),("dˌoniˈɑ","donjˈɑ"),("mˈuːhɑʃ","muːhˈɑʃ"),("xˈodeʃ","xodˈeʃ"),(" ˈoːftˈɑd,"," oftˈɑd,"),("ɡorˈosneː","ɡorosnˈe"),("paʃˈimun","paʃimˈun"),("jˈek haftˈe","jek haftˈe"),("ˈaːndˈɑxat","andˈɑxt"),("zˈɑbolestˈɑn","zɑbolestˈɑn"),("ʃˈenid","ʃenˈid"),(" kˈeː "," ke "),("nadˈideː","nadidˈe"),("mˌaxfiˈɑneː","maxfijɑnˈe"),("dˈelam nˌemiˈɑd","delˈam nˈemijɑd"),("kˈamand","kamˈand"),("dˈivɑr","divˈɑr"),("mˈɑrduʃ","mɑrdˈuːʃ"),("manˈuːtʃehr","manuːtʃˈehr"),("xˈaʃmɡin","xaʃmɡˈin"),("bˈoruː","bˈoro"),("ˈaːvatˌaʃdidl","avvˈal"),("tˌavalˌotaʃdˈidde","tavallˈode"),("sinˈadoxt","sindˈoxt"),("ˈaːzaʃ","ˈazaʃ"),("ɡˈereft","ɡerˈeft"),("ˈɑsib nˈazan","ɑsˈib nˈazane"),("kˈɑbol","kɑbˈol"),("setˈɑreːʃenˈɑshˈɑ","setɑreʃenɑshˈɑ"),("ˈeːmtehˈɑn","emtehˈɑn"),("hˈamjˈeː mˌoʔamˈɑhɑ","hamˈeje moʔammɑhˈɑ"),("dˈeraxt","derˈaxt"),("rˈɑzi ","rɑzˈi "),("ʔarˈuːsi","ʔaruːsˈi"),("pˌesarˈeʃuːn kˈej","pesarˈeʃuːn kˈi"),("beː sˈɑm","be sˈɑm"),("kˈoduːm","kodˈuːm"),("bˈuːsid,","buːsˈid,"),("zibˈɑtar","zibɑtˈar"),("dˈoroʃt","dorˈoʃt"),("bˈɑrdɑr","bɑrdˈɑr"),("bˈatʃtʃahʃˈir","batʃtʃeʃˈir"),("bˈatʃtʃah","batʃtʃˈe"),("sˈanɡin","sanɡˈin"),("xˈandid","xandˈid"),(" ˈoːftˈɑd!"," oftˈɑd!"),("ˈɑtiʃ rˈuːʃan","ɑtˈiʃ roʃˈan"),("kˈami az","kamˈi az"),("sˈuzund","suzˈuːnd"),("tˈɑrik","tɑrˈik"),("mˈiʃeː","mˈiʃe"),("mibˈuːseː","mibˈuːse"),("mˈɑdar","mɑdˈar"),("pˈahluːʃ","pahlˈuːʃ"),("bˈiruːn","birˈuːn"),("dˈɑnˈɑ","dɑnˈɑ"),("nozˈɑdi","noːzɑdˈi"),("bˈoland","bolˈand"),("bˌidɑr","bidˈɑr"),("rˈɑhat","rɑhˈat"),("ˈeːsme","ˈesme"),("ˈaːbriʃˌam","abriʃˈam"),("ʔˌaruːsˈaki","ʔaruːsakˈi"),("duːxˈatan","duːxtˈan"),("ˈaːsb","ˈasb"),("barˈɑj pˌedarbozˈorɡeʃ","barˈɑje pedarbozorɡˈeʃ"),("fˌerestˈɑdan","ferestˈɑdan"),("pˈarid","parˈid"),("iːn kˈeː,","ˈiːn ke,"),("ˈaːndˈɑzeːjˈeː","andɑzˈeje"),("tujˈee bˈaʔzi nˈosxeːhˈɑ","tˈuːje baʔzˈi nosxehˈɑ"),("zˈandʒir pˈɑreː","zandʒˈir pɑrˈe"),("nˈuːdʒavn","noːdʒavˈuːn"),("zˈarbeː","zarbˈe"),("zˈamin","zamˈin"),("tˌahamotˈaʃdidl","tahammˈol"),("mitˌuneː","mitˈuːne"),("tahammˈol kˈon?","tahammˈol kˈone?"),("dˈɑje,","dɑjˈe,"),("xˌode mˈan","xˈode mˈan")]
np.random.seed(4)
W=glob.glob(K+'sherpa-onnx-whisper-small/*');f=lambda k:[x for x in W if k in x][0]
asr=s.OfflineRecognizer.from_whisper(f('encoder.int8'),f('decoder.int8'),f('tokens'),language='fa',num_threads=2)
out=[np.zeros(int(.25*sr))];T=[];cfg=SynthesisConfig(length_scale=.93,noise_scale=.55,noise_w_scale=.6);pos=len(out[0])
for i,l in enumerate(json.load(open('lines.json'))):
  xs=[]
  for p in t.phonemize(l):
    p=''.join(p)
    for a,b in R:p=p.replace(a,b)
    print(p)
    x=np.asarray(t.phoneme_ids_to_audio(t.phonemes_to_ids(list(p)),cfg)).squeeze()
    x,_=librosa.effects.trim(x,top_db=38);xs+=[x,np.zeros(int(.22*sr))]
  x=np.concatenate(xs[:-1]).astype('float32');x*=.85/abs(x).max()
  st=pos/sr;d=len(x)/sr;gap=np.zeros(int(.5*sr));out+=[x,gap];pos+=len(x)+len(gap)
  T.append(dict(i=i,start=round(st,3),end=round(st+d,3)))
  y=librosa.resample(np.pad(x,(0,sr)),orig_sr=sr,target_sr=16000)
  r=asr.create_stream();r.set_option('max_tokens_per_second','20');r.accept_waveform(16000,y);asr.decode_stream(r);print(i,round(st,2),round(d,2),r.result.text)
out.append(np.zeros(int(1.6*sr)));o=np.concatenate(out);sf.write('build/voice.wav',o,sr)
json.dump(dict(total=len(o)/sr,lines=T),open('build/timing.json','w'));print(len(o)/sr)
