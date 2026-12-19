#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."
ROOT=$(pwd)
sudo apt-get update -y >/dev/null
sudo apt-get install -y strace python3 >/dev/null
export WORK_DIR=/tmp/crashlab_work
mkdir -p data raw
rm -f data/*.csv raw/*
WL="editor_save config_truncate_rewrite log_append_fsync log_append_nosync sqlite_transactions bulk_copy_nosync multi_file_update"
for w in $WL; do
  echo "== $w"
  rm -rf "$WORK_DIR/$w"; mkdir -p "$WORK_DIR/$w"
  ( while true; do
      echo "$(date +%s.%N),$(awk '/^Dirty:/{d=$2} /^Writeback:/{w=$2} END{print d","w}' /proc/meminfo)"
      sleep 0.01
    done > raw/meminfo_$w.txt ) &
  SP=$!
  strace -f -ttt -T -y -s 0 \
    -e trace=openat,open,creat,write,pwrite64,writev,fsync,fdatasync,sync_file_range,rename,renameat,renameat2,unlink,unlinkat,mkdir,mkdirat,ftruncate,truncate,close,sync,syncfs \
    -o raw/$w.strace python3 tools/workloads.py $w
  sleep 1
  kill $SP 2>/dev/null || true; wait $SP 2>/dev/null || true
  python3 tools/parse_strace.py $w raw/$w.strace data/trace_$w.csv "$WORK_DIR/$w"
  ( echo "epoch,dirty_kb,writeback_kb"; cat raw/meminfo_$w.txt ) > data/meminfo_$w.csv
done
head -n 1 data/trace_editor_save.csv > data/all_ops.csv
for f in data/trace_*.csv; do tail -n +2 "$f" >> data/all_ops.csv; done
{
 echo "kernel=$(uname -r)"; echo "os=$(. /etc/os-release; echo $PRETTY_NAME)"
 echo "fs=$(df -T /tmp | awk 'NR==2{print $2}')"; echo "date=$(date -Is)"
} > data/environment.txt
echo; wc -l data/*.csv; echo; cut -d, -f1,5 data/all_ops.csv | sort | uniq -c | sort -rn | head -30
