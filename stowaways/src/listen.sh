#!/bin/bash
# Plays a file on the real SID board board and records the sound card line input to rec/<name>.wav.
# Play FILE on the board for SECS seconds and record line-in: listen.sh FILE SECS NAME [player args]
cd "$(dirname "$0")"; f=$1; s=$2; n=$3; shift 3
timeout $((s+10)) ffmpeg -y -loglevel error -f pulse -i default -t $((s+4)) -ac 2 -ar 48000 rec/$n.wav &
sleep 3; timeout -s INT $((s+3)) sidplayer -t $s "$@" "$f" </dev/null >play.log 2>&1; wait
