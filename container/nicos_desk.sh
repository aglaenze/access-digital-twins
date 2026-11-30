#!/usr/bin/env bash
# The NICOS control room of ONE student of an online class (start.sh nicos-desk), in a pod of its own created by the
# class server (container/nicos_spawner.py): a virtual screen (TigerVNC), the NICOS window of ESS for the instrument of
# the student (container/control_room.sh, with the data chain of ESS: --ess), and noVNC (websockify) on port 6080, which
# the class server relays under the address of the class (…/twin-class/nicos/<student>/): the student sees the real
# NICOS in a tab of the class page, nothing to install.
#
# Environment (set by nicos_spawner.py):
#   TWIN_STUDENT      the student (anon_<sid>, as web_user.py names them): their proposals in the user office
#   TWIN_INSTRUMENT   odin or loki
#   TWIN_SHARED_ROOT  the volume of the class (default /data/twin): the data of the proposals, the user office, the
#                     class, the upstream McStas parts and the caches are shared with the class server and the other
#                     students; NICOS, Kafka and the twin server of this student keep their own files apart, in
#                     <shared>/nicos-pods/<student> (several NICOS on one volume would mix their caches and logs)
#   DESK_GEOMETRY     size of the virtual screen (default 1600x1000; noVNC scales it to the tab)
set -u
SHARED="${TWIN_SHARED_ROOT:-/data/twin}"
STUDENT="${TWIN_STUDENT:?TWIN_STUDENT is not set}"
INSTR="${TWIN_INSTRUMENT:-odin}"
case "$STUDENT" in *[!A-Za-z0-9_-]*) echo "bad student id: $STUDENT"; exit 1 ;; esac
case "$INSTR" in odin|loki) ;; *) echo "bad instrument: $INSTR"; exit 1 ;; esac

# its own run root, the shared parts linked into it
POD="$SHARED/nicos-pods/$STUDENT"
mkdir -p "$POD/odin" "$POD/loki" "$SHARED/data" "$SHARED/user_office"
for x in "$SHARED"/*; do
  n=$(basename "$x")
  case "$n" in nicos|kafka|odin|loki|slots|nicos-pods|livedata|filewriter) ;; *) ln -sfn "$x" "$POD/$n" ;; esac
done
for i in odin loki; do
  [ -d "$SHARED/$i" ] || continue
  for x in "$SHARED/$i"/*; do
    n=$(basename "$x")
    case "$n" in nicos|anon_*) ;; *) ln -sfn "$x" "$POD/$i/$n" ;; esac   # (not the sessions of the web pages)
  done
done
export TWIN_RUN_ROOT="$POD" TWIN_USER="$STUDENT" TWIN_INSTRUMENT="$INSTR"
export ODIN_SESSION="$STUDENT" LOKI_SESSION="$STUDENT"
export TWIN_KAFKA_RETENTION_MS="${TWIN_KAFKA_RETENTION_MS:-600000}"   # its streams kept 10 min (many brokers on one volume)

# the virtual screen, its window manager, the control room (NICOS of the instrument, opened again when closed)
export DISPLAY=:1
Xvnc :1 -geometry "${DESK_GEOMETRY:-1600x1000}" -depth 24 -SecurityTypes None -localhost yes -AlwaysShared \
     > "$POD/xvnc.log" 2>&1 &
for i in $(seq 1 50); do xdpyinfo >/dev/null 2>&1 && break; sleep 0.2; done
sh "$HOME/twin/container/control_room.sh" > "$POD/control_room.log" 2>&1 &

# noVNC: the page and the websocket of the screen, on port 6080 (the class server relays it; nothing else is exposed)
NOVNC=/usr/share/novnc
exec websockify --web "$NOVNC" 0.0.0.0:6080 localhost:5901
