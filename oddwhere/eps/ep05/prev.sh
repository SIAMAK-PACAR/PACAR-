# low quality look at a few frames of each scene: prev.sh "scene:n:frames ..."
cd "$(dirname "$0")"; export TH=1
for x in $1; do IFS=: read s n f <<< "$x"; echo $s; done >/dev/null
printf '%s\n' $1 | xargs -P2 -I{} bash -c 'IFS=: read s n f <<< "{}"; ONLY=$f python3 film.py ${PC:-22} 6 pv/$s $s $n > pv/$s.log 2>&1 || tail -4 pv/$s.log; grep -E "Error|line" pv/$s.log | head -5'
