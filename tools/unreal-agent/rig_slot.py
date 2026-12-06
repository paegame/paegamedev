#!/usr/bin/env python3
r"""rig_slot.py: one engine slot of the machine, taken before an engine or a build starts and given back when it ends.

Needs:  Python 3.8+, standard library only; Windows, Linux or macOS.
Fits:   around every headless boot, editor session and build that several agents start on one machine.
Taken:  6 Dec 2026.

    python rig_slot.py status                          who holds which slot, who waits, engines up, memory free
    python rig_slot.py run OWNER -- CMD [ARG ...]      wait for a slot, run CMD, give the slot back; exits with CMD's code
    python rig_slot.py run --alone OWNER -- CMD ...    the same, holding EVERY slot (the machine alone)

    import rig_slot                                     the same from Python
    slot = rig_slot.acquire("builder-1")                waits for a free slot AND the memory for one more engine
    try:
        ...start the engine, wait for it to end...
    finally:
        rig_slot.release(slot)

Where: the slot files live in one folder every agent on the machine shares: --dir, else $RIG_SLOT_DIR, else
<root>/Saved/rig, where root is $PAE_PROJECT or the main checkout of the git repo you are in (so every worktree
sees the same slots, as with editor_lock.py). The folder holds slots.txt (how many slots: the first number in it,
default 2), slot1.lock ... slotN.lock (owner|pid|time) and queue/ (one ticket per waiter).

Why each part (each one is a failure that happened first):

  The slot is a lock file made with an exclusive create. Agents that each polled the same gate ("at most one
      other engine up, 9 GB free") passed it in the same minute, a third engine started, and the machine ran
      out of memory. A gate that is read and then acted on is a race; a file only one process can create is not.
  A waiter holds a ticket, and a slot goes to the oldest live ticket. An agent that gave its slot back and asked
      again at once kept winning it, while a third agent waited a quarter of an hour.
  A build holds a slot too (name it "<agent>-build", build both targets, give it back). A compile beside a
      running engine ran the machine out of memory and the harness stopped every command.
  Asking whether a holder is alive opens its process, and the engines are counted from one process snapshot.
      Polling `tasklist` every few seconds from five waiters cost about a core of CPU through a frame-time
      reading, which spoiled the reading.
  Only a definite answer reads a holder as gone ("no process has this id", or "it has exited"); an uncertain
      one (access denied, a failed call) reads it as alive. A waiter stopped mid-wait once judged a live holder
      stale because its own `tasklist` child had been killed first and returned nothing, and cleared a live lock.
  A frame-time reading wants the machine alone (another agent's rendering engine spoils it): acquire_all() waits
      its turn in the same queue and then holds every slot. While the machine is held alone, waiters make their
      full check every 30 s and otherwise only look at the slot files once a second, so the queue moves the
      moment the reading gives the machine back.

The slots are the rule; the two reads at the moment of taking one (engines running, memory free) are the backstop
for an engine somebody started outside the slots. A holder is a process: when it dies its slot is stale and the
next caller clears it. `status` ends nothing and frees nothing.

Env:  RIG_SLOT_DIR       the shared folder (see Where)
      RIG_MIN_FREE_GB    memory that must be free to take a slot (default 9)
      RIG_ENGINE_PREFIX  process names counted as engines, by prefix, case-insensitive (default UnrealEditor)
"""
import ctypes
import errno
import os
import subprocess
import sys
import time

MIN_FREE_GB = float(os.environ.get("RIG_MIN_FREE_GB") or 9.0)
ENGINE_PREFIX = (os.environ.get("RIG_ENGINE_PREFIX") or "UnrealEditor").lower()
ALONE_POLL = 30.0        # seconds between a waiter's full checks while the machine is held alone
IS_WIN = sys.platform == "win32"
_DIR = None


# ------------------------------------------------------------------------------------------------ where

def default_dir():
    env = os.environ.get("RIG_SLOT_DIR")
    if env:
        return env
    root = os.environ.get("PAE_PROJECT")
    if not root:
        try:
            common = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                                    capture_output=True, text=True, check=True).stdout.strip()
            root = os.path.dirname(os.path.abspath(common)) if common else None
        except (OSError, subprocess.CalledProcessError):
            root = None
    return os.path.join(root or os.getcwd(), "Saved", "rig")


def rig_dir():
    global _DIR
    if _DIR is None:
        _DIR = default_dir()
    return _DIR


def set_dir(path):
    global _DIR
    _DIR = os.path.abspath(path)


def _slots():
    try:
        with open(os.path.join(rig_dir(), "slots.txt")) as f:
            return max(1, int(f.read().split()[0]))
    except Exception:
        return 2


def _queue():
    return os.path.join(rig_dir(), "queue")


# ------------------------------------------------------------------------------------------------ the machine

if IS_WIN:
    _k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _k32.OpenProcess.restype = ctypes.c_void_p
    _k32.OpenProcess.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
    _k32.WaitForSingleObject.restype = ctypes.c_ulong
    _k32.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    _k32.GetExitCodeProcess.restype = ctypes.c_int
    _k32.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
    _k32.CloseHandle.restype = ctypes.c_int
    _k32.CloseHandle.argtypes = [ctypes.c_void_p]
    _k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    _k32.CreateToolhelp32Snapshot.argtypes = [ctypes.c_ulong, ctypes.c_ulong]

    class _PE32(ctypes.Structure):
        _fields_ = [("dwSize", ctypes.c_ulong), ("cntUsage", ctypes.c_ulong), ("th32ProcessID", ctypes.c_ulong),
                    ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", ctypes.c_ulong),
                    ("cntThreads", ctypes.c_ulong), ("th32ParentProcessID", ctypes.c_ulong),
                    ("pcPriClassBase", ctypes.c_long), ("dwFlags", ctypes.c_ulong), ("szExeFile", ctypes.c_wchar * 260)]

    _k32.Process32FirstW.restype = ctypes.c_int
    _k32.Process32FirstW.argtypes = [ctypes.c_void_p, ctypes.POINTER(_PE32)]
    _k32.Process32NextW.restype = ctypes.c_int
    _k32.Process32NextW.argtypes = [ctypes.c_void_p, ctypes.POINTER(_PE32)]

_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_SYNCHRONIZE = 0x00100000
_ERROR_INVALID_PARAMETER = 87     # OpenProcess's answer when no process has the id
_STILL_ACTIVE = 259
_WAIT_OBJECT_0 = 0
_TH32CS_SNAPPROCESS = 0x2
_INVALID_HANDLE = ctypes.c_void_p(-1).value


def alive(pid):
    """Whether process `pid` runs, without starting a process. Dead only on a definite answer; uncertain reads alive."""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if pid == os.getpid():
        return True
    if not IS_WIN:
        try:
            os.kill(pid, 0)
        except OSError as e:
            return e.errno != errno.ESRCH      # EPERM: it exists, it is somebody else's
        return True
    h = _k32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION | _SYNCHRONIZE, False, pid)
    if not h:
        if ctypes.get_last_error() == _ERROR_INVALID_PARAMETER:
            return False                        # no process has this id
        h = _k32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not h:
            return True                         # access denied or another failure: it exists, or we cannot tell
        try:
            code = ctypes.c_ulong(0)
            if _k32.GetExitCodeProcess(h, ctypes.byref(code)):
                return code.value == _STILL_ACTIVE
            return True
        finally:
            _k32.CloseHandle(h)
    try:
        return _k32.WaitForSingleObject(h, 0) != _WAIT_OBJECT_0   # signalled means it has exited
    finally:
        _k32.CloseHandle(h)


def process_names():
    """The running processes' executable names, from one snapshot."""
    if IS_WIN:
        snap = _k32.CreateToolhelp32Snapshot(_TH32CS_SNAPPROCESS, 0)
        if not snap or snap == _INVALID_HANDLE:
            raise OSError("no process snapshot")
        try:
            pe = _PE32()
            pe.dwSize = ctypes.sizeof(_PE32)
            names = []
            ok = _k32.Process32FirstW(snap, ctypes.byref(pe))
            while ok:
                names.append(pe.szExeFile)
                ok = _k32.Process32NextW(snap, ctypes.byref(pe))
            return names
        finally:
            _k32.CloseHandle(snap)
    out = subprocess.run(["ps", "-axo", "comm"], capture_output=True, text=True, errors="replace").stdout
    return [os.path.basename(l.strip()) for l in out.splitlines()[1:] if l.strip()]


def engines_up():
    try:
        return sum(1 for n in process_names() if n.lower().startswith(ENGINE_PREFIX))
    except OSError:
        return 0


def free_gb():
    """Memory free for a new process, in GB; None where it cannot be read."""
    try:
        if IS_WIN:
            class MS(ctypes.Structure):
                _fields_ = [("l", ctypes.c_ulong), ("load", ctypes.c_ulong)] + \
                           [(n, ctypes.c_ulonglong) for n in ("tp", "ap", "tpf", "apf", "tv", "av", "ae")]
            m = MS()
            m.l = ctypes.sizeof(MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.ap / 2 ** 30
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) / 2 ** 20
    except Exception:
        pass
    return None


# ------------------------------------------------------------------------------------------------ slots and tickets

def _read(path):
    try:
        with open(path) as f:
            owner, pid, when = f.read().split("|")[:3]
        return owner, int(pid), when
    except Exception:
        return None


def holders():
    r = []
    for i in range(1, _slots() + 1):
        p = os.path.join(rig_dir(), "slot%d.lock" % i)
        if os.path.exists(p):
            r.append((p, _read(p)))
    return r


def _try_take(owner):
    os.makedirs(rig_dir(), exist_ok=True)
    for i in range(1, _slots() + 1):
        p = os.path.join(rig_dir(), "slot%d.lock" % i)
        if os.path.exists(p):
            h = _read(p)
            if h is None:
                try:
                    if time.time() - os.path.getmtime(p) < 20:   # being written this second: not stale
                        continue
                except OSError:
                    continue
            elif alive(h[1]):
                continue
            try:
                os.remove(p)                                     # its holder is gone: stale
            except OSError:
                continue
        try:
            fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except OSError:
            continue                                             # another agent took it this instant
        with os.fdopen(fd, "w") as f:
            f.write("%s|%d|%s" % (owner, os.getpid(), time.strftime("%Y-%m-%d %H:%M:%S")))
        return p
    return None


def _ticket(owner):
    os.makedirs(_queue(), exist_ok=True)
    p = os.path.join(_queue(), "%020d_%d_%s.t" % (time.time_ns(), os.getpid(), owner))
    open(p, "w").close()
    return p


def waiting():
    """The live tickets, oldest first, as (file name, pid, owner); a ticket whose holder is gone is cleared."""
    r = []
    try:
        names = sorted(os.listdir(_queue()))
    except OSError:
        return r
    for n in names:
        try:
            _, pid, owner = n[:-2].split("_", 2)
            pid = int(pid)
        except ValueError:
            continue
        if alive(pid):
            r.append((n, pid, owner))
        else:
            try:
                os.remove(os.path.join(_queue(), n))
            except OSError:
                pass
    return r


def _ahead(ticket):
    """How many slots the older live tickets wait for (a ticket for the machine alone waits for every slot)."""
    mine = os.path.basename(ticket)
    return sum(_slots() if owner.endswith("-alone") else 1 for n, _, owner in waiting() if n < mine)


def _free_slots():
    return _slots() - sum(1 for _, h in holders() if h is None or alive(h[1]))


def held_alone():
    return any(h is not None and h[0].endswith("-alone") and alive(h[1]) for _, h in holders())


def _slot_files():
    """The slot files as they stand: a look that starts and opens no process."""
    r = []
    for i in range(1, _slots() + 1):
        try:
            st = os.stat(os.path.join(rig_dir(), "slot%d.lock" % i))
            r.append((st.st_mtime_ns, st.st_size))
        except OSError:
            r.append(None)
    return r


def _nap(poll):
    if not held_alone():
        time.sleep(poll)
        return
    seen = _slot_files()
    end = time.time() + max(poll, ALONE_POLL)
    while time.time() < end:
        time.sleep(1.0)
        if _slot_files() != seen:
            return


def _memory_ok(min_free_gb):
    f = free_gb()
    return f is None or f >= min_free_gb, f


def acquire(owner, min_free_gb=MIN_FREE_GB, poll=5, log=print):
    """Blocks until a slot is held and the machine has the memory for one more engine; returns the slot's path.
    First come, first served: a slot is tried only when fewer waiters are ahead than there are slots free."""
    said = 0.0
    ticket = _ticket(owner)
    try:
        while True:
            if not os.path.exists(ticket):                       # swept by hand: back to the end of the line
                ticket = _ticket(owner)
            ahead = _ahead(ticket)
            p = _try_take(owner) if ahead < _free_slots() else None
            why = "no slot free: %s; %d ahead in the queue" % (
                ", ".join("%s since %s" % (h[0], h[2]) if h else "?" for _, h in holders()) or "none held", ahead)
            if p:
                ok, f = _memory_ok(min_free_gb)
                n = engines_up()
                if ok and n < _slots():
                    return p
                release(p)
                why = "a slot was free but %d engines are up, %s GB free" % (n, "?" if f is None else "%.1f" % f)
            if time.time() - said > 600:
                log(time.strftime("%H:%M:%S ") + "rig_slot: %s waits (%s)" % (owner, why))
                said = time.time()
            _nap(poll)
    finally:
        try:
            os.remove(ticket)
        except OSError:
            pass


def acquire_all(owner, min_free_gb=MIN_FREE_GB, poll=5, log=print):
    """The machine alone: waits until this caller is first in the queue, every slot is free and no engine is up,
    then holds every slot. Returns the slots' paths for release_all. Keep it as short as the reading."""
    said = 0.0
    name = owner + "-alone"
    ticket = _ticket(name)
    try:
        while True:
            if not os.path.exists(ticket):
                ticket = _ticket(name)
            ahead = _ahead(ticket)
            why = "%d ahead in the queue, %d of %d slots free, %d engines up" % (
                ahead, _free_slots(), _slots(), engines_up())
            if ahead == 0 and _free_slots() == _slots():
                got = [p for p in (_try_take(name) for _ in range(_slots())) if p]
                ok, f = _memory_ok(min_free_gb)
                n = engines_up()
                if len(got) == _slots() and ok and n == 0:
                    return got
                release_all(got)
                why = "took %d of %d slots, %d engines up, %s GB free" % (
                    len(got), _slots(), n, "?" if f is None else "%.1f" % f)
            if time.time() - said > 600:
                log(time.strftime("%H:%M:%S ") + "rig_slot: %s waits for the machine alone (%s)" % (owner, why))
                said = time.time()
            _nap(poll)
    finally:
        try:
            os.remove(ticket)
        except OSError:
            pass


def release(path):
    """Give a slot back. Only its own holder's process removes it."""
    try:
        h = _read(path)
        if h is None or h[1] == os.getpid():
            os.remove(path)
    except OSError:
        pass


def release_all(paths):
    for p in paths:
        release(p)


# ------------------------------------------------------------------------------------------------ main

def status():
    f = free_gb()
    print("slots %d, engines up %d, free %s GB  (%s)" % (_slots(), engines_up(), "?" if f is None else "%.1f" % f,
                                                         rig_dir()))
    for p, h in holders():
        state = "unreadable" if h is None else ("alive" if alive(h[1]) else "STALE")
        print("  %s %s %s" % (os.path.basename(p), "|".join(str(x) for x in h) if h else "", state))
    for i, (n, pid, owner) in enumerate(waiting(), 1):
        print("  waiting %d: %s (pid %d) since %s" % (i, owner, pid,
                                                      time.strftime("%H:%M:%S", time.localtime(int(n[:20]) / 1e9))))
    return 0


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = list(argv[1:])
    if len(args) >= 2 and args[0] == "--dir":
        set_dir(args[1])
        args = args[2:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if args else 64
    if args[0] == "status":
        return status()
    if args[0] == "run":
        rest = args[1:]
        alone = bool(rest) and rest[0] == "--alone"
        if alone:
            rest = rest[1:]
        if len(rest) < 3 or rest[1] != "--":
            print("usage: rig_slot.py run [--alone] OWNER -- CMD [ARG ...]")
            return 64
        owner, cmd = rest[0], rest[2:]
        slots = acquire_all(owner) if alone else [acquire(owner)]
        print("RIG_SLOT held by %s: %s" % (owner, ", ".join(os.path.basename(p) for p in slots)), flush=True)
        try:
            return subprocess.call(cmd)
        finally:
            release_all(slots)
            print("RIG_SLOT released by %s" % owner, flush=True)
    print("usage: rig_slot.py [--dir DIR] status | run [--alone] OWNER -- CMD [ARG ...]")
    return 64


if __name__ == "__main__":
    sys.exit(main(sys.argv))
