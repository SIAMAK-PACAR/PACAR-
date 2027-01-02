# finals. two workers, resumable (existing frames are skipped). about 24 s per frame per core
cd "$(dirname "$0")"; export TH=1 DQ=BALANCED DP=FAST MB=4 DB=3; P=66; Q=${Q:-5}; mkdir -p fin
a(){ python3 film.py $P $Q fin/$1 $1 $2 >fin/$1.log 2>&1 || tail -3 fin/$1.log; }
if [ "$1" = 1 ]; then a tick 95; a hotel 66; a tap 83; a grow 46; a street 65; a puff 52; a end 43
else a beer 91; a late 87; a alone 84; a flood 81; a hook 63; a pipe 48; fi
echo done$1 >> fin/done
