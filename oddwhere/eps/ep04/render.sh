# finals. two workers, resumable (existing frames are skipped)
cd "$(dirname "$0")"; export TH=1; P=66; Q=${Q:-10}; mkdir -p fin
a(){ python3 film.py $P $Q fin/$1 $1 $2 >fin/$1.log 2>&1 || tail -3 fin/$1.log; }
if [ "$1" = 1 ]; then a hook 36; a no 36; a warm 60; a four 48; a man 60; a move 46; a wake 32
else a push 32; a lift 48; a loaf 40; a where 48; a wheel 44; a calm 50; a end 38; T=.7 python3 film.py 100 26 fin/cov.png cover >/dev/null 2>&1; fi
echo done$1 >> fin/done
