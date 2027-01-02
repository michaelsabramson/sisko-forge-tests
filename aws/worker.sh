#!/bin/bash
# Deck Lab spot worker (cloud-init user data). Placeholders __X__ are filled by the launcher.
# Plays games for PLAYMIN minutes on every core, uploads results, then powers off
# (instance-initiated shutdown = terminate). A hard shutdown timer guards against hangs.
shutdown -h +__MAXMIN__
exec > /var/log/decklab.log 2>&1
export AWS_DEFAULT_REGION=__REGION__
B=__BUCKET__; JOB=__JOB__; KEY=__KEY__; PLAYMIN=__PLAYMIN__
T0=$(date +%s)
TOK=$(curl -s -X PUT http://169.254.169.254/latest/api/token -H 'X-aws-ec2-metadata-token-ttl-seconds: 600')
md(){ curl -s -H "X-aws-ec2-metadata-token: $TOK" http://169.254.169.254/latest/meta-data/$1; }
ID=$(md instance-id); TYPE=$(md instance-type); AZ=$(md placement/availability-zone)
dnf install -y -q java-21-amazon-corretto-headless
mkdir -p /opt/dl && cd /opt/dl
aws s3 cp --quiet s3://$B/engines/$KEY.tgz e.tgz && tar xzf e.tgz && rm e.tgz
mkdir -p out/calib/values
T1=$(date +%s)
NP=$(nproc); FLAGS="$(cat flags.txt)"; DECKS="$(cat decks.txt)"
for p in $(seq 1 $NP); do
  timeout -k 30s ${PLAYMIN}m java $FLAGS -cp "eng/runner:eng/lib/*" Run res 100000 $((__SEED__+p*101)) 900 nolog $DECKS > g$p.log 2> g$p.err &
done
wait
T2=$(date +%s)
GAMES=$(cat g*.log | grep -ac '^G[0-9]* winner=')
MS=$(cat g*.log | grep -a '^GSTAT' | awk -F'\t' '{s+=$3} END{print s+0}')
OOM=$(cat g*.err | grep -ac 'OutOfMemoryError')
MEM=$(free -m | awk '/Mem:/{print $2}')
cat > summary.json <<EOF
{"id":"$ID","type":"$TYPE","az":"$AZ","cores":$NP,"mem_mb":$MEM,"boot_s":$((T1-T0)),"play_s":$((T2-T1)),"games":$GAMES,"game_ms_sum":$MS,"oom":$OOM}
EOF
tar czf logs.tgz g*.log g*.err /var/log/decklab.log 2>/dev/null
aws s3 cp --quiet summary.json s3://$B/work/$JOB/$ID.summary.json
aws s3 cp --quiet logs.tgz s3://$B/work/$JOB/$ID.logs.tgz
shutdown -h now
