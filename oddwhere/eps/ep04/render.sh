# finals. two workers, resumable (existing frames are skipped)
cd "$(dirname "$0")"; export TH=1; P=66; Q=${Q:-10}; mkdir -p fin
a(){ python3 film.py $P $Q fin/$1 $1 $2 >fin/$1.log 2>&1 || tail -3 fin/$1.log; }
if [ "$1" = 1 ]; then a hook 36; a no 36; a warm 84; a four 56; a man 84; a move 50; a wake 32
else a push 32; a lift 50; a loaf 42; a where 56; a wheel 46; a calm 72; a end 38; T=.7 python3 film.py 100 26 fin/cov.png cover >/dev/null 2>&1; fi
echo done$1 >> fin/done
