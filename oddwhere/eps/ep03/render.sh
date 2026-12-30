# finals. two workers, resumable (existing frames are skipped)
cd "$(dirname "$0")"; export TH=1; P=66; Q=${Q:-10}
a(){ python3 film.py $P $Q fin/$1 $1 $2; }
if [ "$1" = 1 ]; then a hook 46; a pig 28; a slow 56; a air 24; a wait 40
else [ -s fin/church_d.png ] || python3 film.py 100 24 fin/church.png church depth; a years 54; a keys 36; a wrong 36; a ticket 40; a crowd 56; a clock 44; fi
echo done$1 >> fin/done
[ "$1" = 1 ] && F1=1 python3 film.py 100 30 fin/cov cover 2
[ "$1" = 1 ] && a pig 28
