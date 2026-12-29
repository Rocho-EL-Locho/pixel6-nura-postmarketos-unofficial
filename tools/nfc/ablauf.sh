# Ablauf in der VM: entsperrt, Karten, Sperren, Bildschirm aus, Schreiben, Karte mitten im Lesen weg
N="python3 /vm/oriole-nfc"
state(){ sleep $1; echo "[$2] $($N status) | Hinweise: $(grep -c NOTE /run/mocks.log)"; }
lock(){ gdbus call --session -d test.Lock -o /t -m test.Lock.Set $1 >/dev/null; }
tap(){ gdbus call --session -d test.Lock -o /t -m test.Lock.Tap 5 >/dev/null; sleep 0.5; }
$N daemon > /run/daemon.log 2>&1 & D=$!
state 2 "entsperrt, keine Karte"
echo url > /run/tag; state 2 "Karte mit Link"; tail -1 /run/mocks.log; rm /run/tag; state 3 "Karte weg"
echo wifi > /run/tag; state 2 "WLAN-Karte"; tap; grep -c WIFI /run/mocks.log
lock true; state 2 "gesperrt, Karte liegt an"; lock false; state 2 "entsperrt, Karte liegt an"; rm /run/tag; sleep 3
echo Off > /run/dpms; state 4 "Bildschirm aus"; echo On > /run/dpms; state 4 "Bildschirm an"
(sleep 1; echo empty > /run/tag) & $N write https://example.org/neu --wait 10; rm /run/tag; sleep 3; echo keep > /run/tag; state 2 "beschrieben"; tail -1 /run/mocks.log; rm /run/tag; sleep 2
for i in 1 15 2 25 3 35 4 5 6; do echo text > /run/tag; sleep 0.$i; lock true; sleep 0.2; lock false; sleep 0.$i; rm -f /run/tag; sleep 0.1; done; state 3 "nach schnellem Wechsel"
kill $D; wait $D; echo "Dienst beendet: $?"; $N status; cat /run/daemon.log /run/model.err; dmesg | grep -i 'segfault\|BUG:\|WARNING:'
