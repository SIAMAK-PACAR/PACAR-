# finals. two workers, resumable (existing frames are skipped)
cd "$(dirname "$0")"; export TH=1; P=66; Q=11
s(){ [ -s fin/$1_d.png ] || python3 film.py 100 24 fin/$1.png $1 depth; }
if [ "$1" = 1 ]; then python3 film.py $P $Q fin/walk walk 42; s gate; s fork; python3 film.py $P $Q fin/army army 43; python3 film.py $P $Q fin/legs legs 22; python3 film.py $P $Q fin/snail snail 50
else s digA; s digB; s organ; python3 film.py $P $Q fin/home home 28; python3 film.py $P $Q fin/street street 40; python3 film.py $P $Q fin/map map 56; python3 film.py $P $Q fin/turn turn 56; fi
echo done$1 >> fin/done
