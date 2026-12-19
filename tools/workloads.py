import os, sys, sqlite3, shutil, random

def base():
    return os.path.join(os.environ.get("WORK_DIR", "/tmp/crashlab_work"), sys.argv[1])

def editor_save(d):
    for i in range(20):
        p = os.path.join(d, "doc.txt")
        t = p + ".tmp"
        with open(t, "w") as f:
            f.write("line %d\n" % i * 200)
            f.flush(); os.fsync(f.fileno())
        os.rename(t, p)

def config_truncate_rewrite(d):
    p = os.path.join(d, "app.conf")
    for i in range(20):
        with open(p, "w") as f:
            f.write("key=%d\n" % i * 100)

def log_append_fsync(d):
    with open(os.path.join(d, "app.log"), "a") as f:
        for i in range(60):
            f.write("event %d\n" % i)
            f.flush(); os.fsync(f.fileno())

def log_append_nosync(d):
    with open(os.path.join(d, "app.log"), "a") as f:
        for i in range(60):
            f.write("event %d\n" % i)
            f.flush()

def sqlite_transactions(d):
    c = sqlite3.connect(os.path.join(d, "t.db"))
    c.execute("create table t(id integer primary key, v text)")
    for i in range(15):
        c.execute("begin")
        for j in range(5):
            c.execute("insert into t(v) values(?)", ("x" * 100,))
        c.commit()
    c.close()

def bulk_copy_nosync(d):
    random.seed(42)
    for i in range(25):
        with open(os.path.join(d, "f%d.bin" % i), "wb") as f:
            f.write(random.randbytes(random.choice([4096, 65536, 1048576, 4194304])))

def multi_file_update(d):
    for r in range(10):
        for n in ("a", "b", "c"):
            with open(os.path.join(d, n + ".dat"), "w") as f:
                f.write("round %d\n" % r * 50)
                f.flush(); os.fsync(f.fileno())
        os.unlink(os.path.join(d, "a.dat"))

W = {f.__name__: f for f in (editor_save, config_truncate_rewrite, log_append_fsync,
     log_append_nosync, sqlite_transactions, bulk_copy_nosync, multi_file_update)}

if __name__ == "__main__":
    name = sys.argv[1]
    W[name](base())
