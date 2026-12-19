import re, sys, csv

OPS = {"openat","open","creat","write","pwrite64","writev","fsync","fdatasync","sync_file_range",
       "rename","renameat","renameat2","unlink","unlinkat","mkdir","mkdirat","ftruncate","truncate","close","sync","syncfs"}
LINE = re.compile(r'^(\d+)\s+(\d+\.\d+)\s+(\w+)\((.*)\)\s+=\s+(-?\d+|\?)(?:\s+\w+\s+\([^)]*\))?\s*(?:<(\d+\.\d+)>)?')
FDP = re.compile(r'^(\d+)<([^>]*)>')
STR = re.compile(r'"((?:[^"\\]|\\.)*)"')

def parse(src, workload, dst, only_dir):
    t0 = None
    n = 0
    w = csv.writer(dst)
    for line in src:
        m = LINE.match(line)
        if not m: continue
        pid, ts, op, args, ret, dur = m.groups()
        if op not in OPS: continue
        if only_dir not in args: continue
        ts = float(ts)
        if t0 is None: t0 = ts
        path, size, offset, new = "", 0, "", ""
        fm = FDP.match(args)
        if op in ("write","writev","pwrite64","fsync","fdatasync","ftruncate","close","sync_file_range"):
            if fm: path = fm.group(2)
            if op in ("write","pwrite64"):
                size = int(ret) if ret not in ("?","-1") else 0
                if op == "pwrite64":
                    o = re.search(r',\s*(\d+)\)$', args); offset = o.group(1) if o else ""
            if op == "writev": size = int(ret) if ret not in ("?","-1") else 0
        elif op in ("openat","open","creat","unlink","unlinkat","mkdir","mkdirat","truncate"):
            s = STR.findall(args); path = s[0] if op in ("open","creat","unlink","mkdir","truncate") else (s[0] if s else "")
            if op in ("openat","open") and "O_CREAT" not in args and "O_WRONLY" not in args and "O_RDWR" not in args and "O_APPEND" not in args:
                continue
        elif op in ("rename","renameat","renameat2"):
            s = STR.findall(args); path = s[0] if s else ""; new = s[1] if len(s) > 1 else ""
        if op == "close" and only_dir not in path: continue
        n += 1
        w.writerow([workload, n, round(ts - t0, 6), pid, op, path, new, size, offset, ret,
                    int(float(dur) * 1e6) if dur else 0])

if __name__ == "__main__":
    workload, infile, outfile, only_dir = sys.argv[1:5]
    with open(infile) as s, open(outfile, "w", newline="") as d:
        csv.writer(d).writerow(["workload","seq","time_s","pid","op","path","new_path","size","offset","ret","latency_us"])
        d.flush()
        parse(s, workload, d, only_dir)
