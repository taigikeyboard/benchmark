"""What a running process uses, as macOS itself accounts for it (Activity Monitor's Memory and CPU Time)."""

import ctypes
import functools

_FIELDS = ("user_time", "system_time", "pkg_idle_wkups", "interrupt_wkups", "pageins", "wired_size", "resident_size", "phys_footprint",
           "start_abstime", "exit_abstime", "child_user_time", "child_system_time", "child_pkg_idle_wkups", "child_interrupt_wkups",
           "child_pageins", "child_elapsed_abstime", "diskio_bytesread", "diskio_byteswritten", "cpu_time_qos_default",
           "cpu_time_qos_maintenance", "cpu_time_qos_background", "cpu_time_qos_utility", "cpu_time_qos_legacy", "cpu_time_qos_user_initiated",
           "cpu_time_qos_user_interactive", "billed_system_time", "serviced_system_time", "logical_writes", "lifetime_max_phys_footprint",
           "instructions", "cycles", "billed_energy", "serviced_energy", "interval_max_phys_footprint", "runnable_time")


class _Usage(ctypes.Structure):  # struct rusage_info_v4, <sys/resource.h>
    _fields_ = [("uuid", ctypes.c_uint8 * 16)] + [(name, ctypes.c_uint64) for name in _FIELDS]


@functools.cache
def _system():
    system = ctypes.CDLL("/usr/lib/libSystem.B.dylib", use_errno=True)
    base = (ctypes.c_uint32 * 2)()
    system.mach_timebase_info(base)
    return system, base[0] / base[1] / 1e6  # ticks to ms


def of(pid: int) -> dict:
    system, to_ms = _system()
    usage = _Usage()
    if system.proc_pid_rusage(pid, 4, ctypes.byref(usage)):
        raise OSError(ctypes.get_errno(), f"no usage of process {pid}")
    return {"cpu_ms": (usage.user_time + usage.system_time) * to_ms, "memory_mb": usage.phys_footprint / 1e6,
            "peak_memory_mb": usage.lifetime_max_phys_footprint / 1e6}
