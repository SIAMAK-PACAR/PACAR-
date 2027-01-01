# finals. two workers, resumable (existing frames are skipped)
cd "$(dirname "$0")"; export TH=1; P=66; Q=${Q:-5}; mkdir -p fin
a(){ python3 film.py $P $Q fin/$1 $1 $2 >fin/$1.log 2>&1 || tail -3 fin/$1.log; }
if [ "$1" = 1 ]; then a hook 36; a laugh 61; a game 125; a what 47; a money 29; a many 34; a end 41
else T=.5 python3 film.py 100 18 fin/cov.png cover >/dev/null 2>&1; a clog 75; a garage 89; a flow 70; a cam 73; a valve 49; a plane 24; fi
echo done$1 >> fin/done
