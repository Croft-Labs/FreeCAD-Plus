# SPDX-License-Identifier: LGPL-2.1-or-later
"""Measure host headroom and contain the Windows GUI process and its children."""

import ctypes as ct
from ctypes import wintypes as wt
from contextlib import contextmanager
import os
import subprocess
import uuid
import _winapi


class MemoryStatus(ct.Structure):
    _fields_ = [("length", wt.DWORD), ("load", wt.DWORD)] + [
        (name, ct.c_uint64) for name in (
            "total_physical", "available_physical", "total_page_file", "available_page_file",
            "total_virtual", "available_virtual", "available_extended_virtual",
        )
    ]


class ProcessMemory(ct.Structure):
    _fields_ = [("size", wt.DWORD), ("faults", wt.DWORD)] + [
        (name, ct.c_size_t) for name in (
            "peak_working_set", "working_set", "peak_paged_pool", "paged_pool",
            "peak_nonpaged_pool", "nonpaged_pool", "page_file", "peak_page_file",
        )
    ]


class JobAccounting(ct.Structure):
    _fields_ = [(name, ct.c_int64) for name in (
        "user_time", "kernel_time", "period_user_time", "period_kernel_time",
    )] + [(name, wt.DWORD) for name in (
        "page_faults", "total_processes", "active_processes", "terminated_processes",
    )]


class JobBasicLimits(ct.Structure):
    _fields_ = [
        ("process_time", ct.c_int64), ("job_time", ct.c_int64), ("flags", wt.DWORD),
        ("min_working_set", ct.c_size_t), ("max_working_set", ct.c_size_t),
        ("process_limit", wt.DWORD), ("affinity", ct.c_size_t), ("priority", wt.DWORD),
        ("scheduling_class", wt.DWORD),
    ]


class JobLimits(ct.Structure):
    _fields_ = [
        ("basic", JobBasicLimits), ("io_counters", ct.c_uint64 * 6),
        ("process_memory", ct.c_size_t), ("job_memory", ct.c_size_t),
        ("peak_process_memory", ct.c_size_t), ("peak_job_memory", ct.c_size_t),
    ]


def bind(library, name, result, *args):
    function = getattr(library, name)
    function.restype = result
    function.argtypes = args
    return function


kernel = ct.WinDLL("kernel32", use_last_error=True)
memory_status = bind(kernel, "GlobalMemoryStatusEx", wt.BOOL, ct.POINTER(MemoryStatus))
process_memory = bind(kernel, "K32GetProcessMemoryInfo", wt.BOOL, wt.HANDLE,
                      ct.POINTER(ProcessMemory), wt.DWORD)
create_job = bind(kernel, "CreateJobObjectW", wt.HANDLE, ct.c_void_p, wt.LPCWSTR)
assign_job = bind(kernel, "AssignProcessToJobObject", wt.BOOL, wt.HANDLE, wt.HANDLE)
set_job = bind(kernel, "SetInformationJobObject", wt.BOOL, wt.HANDLE, ct.c_int,
               ct.c_void_p, wt.DWORD)
open_process = bind(kernel, "OpenProcess", wt.HANDLE, wt.DWORD, wt.BOOL, wt.DWORD)
terminate_job = bind(kernel, "TerminateJobObject", wt.BOOL, wt.HANDLE, wt.UINT)
query_job = bind(kernel, "QueryInformationJobObject", wt.BOOL, wt.HANDLE, ct.c_int,
                 ct.c_void_p, wt.DWORD, ct.c_void_p)
close_handle = bind(kernel, "CloseHandle", wt.BOOL, wt.HANDLE)


class StartupInfo(ct.Structure):
    _fields_ = [
        ("cb", wt.DWORD), ("reserved", wt.LPWSTR), ("desktop", wt.LPWSTR), ("title", wt.LPWSTR),
        *[(name, wt.DWORD) for name in ("x", "y", "width", "height", "cols", "rows", "fill", "flags")],
        ("show", wt.WORD), ("reserved_size", wt.WORD), ("reserved_bytes", ct.c_void_p),
        ("stdin", wt.HANDLE), ("stdout", wt.HANDLE), ("stderr", wt.HANDLE),
    ]


class ProcessInfo(ct.Structure):
    _fields_ = [("process", wt.HANDLE), ("thread", wt.HANDLE), ("pid", wt.DWORD), ("tid", wt.DWORD)]


user = ct.WinDLL("user32", use_last_error=True)
create_desktop = bind(user, "CreateDesktopW", wt.HANDLE, wt.LPCWSTR, wt.LPCWSTR,
                      ct.c_void_p, wt.DWORD, wt.DWORD, ct.c_void_p)
close_desktop = bind(user, "CloseDesktop", wt.BOOL, wt.HANDLE)
create_process = bind(kernel, "CreateProcessW", wt.BOOL, wt.LPCWSTR, wt.LPWSTR, ct.c_void_p,
                      ct.c_void_p, wt.BOOL, wt.DWORD, ct.c_void_p, wt.LPCWSTR,
                      ct.POINTER(StartupInfo), ct.POINTER(ProcessInfo))
resume_thread = bind(kernel, "ResumeThread", wt.DWORD, wt.HANDLE)


class DesktopProcess:
    def __init__(self, info):
        self.pid = info.pid
        self.handle = info.process
        self.returncode = None

    def poll(self):
        if _winapi.WaitForSingleObject(self.handle, 0) == _winapi.WAIT_OBJECT_0:
            self.returncode = _winapi.GetExitCodeProcess(self.handle)
        return self.returncode

    def wait(self, timeout):
        if _winapi.WaitForSingleObject(self.handle, int(timeout * 1000)) != _winapi.WAIT_OBJECT_0:
            raise subprocess.TimeoutExpired("FreeCAD Plus", timeout)
        return self.poll()

    def kill(self):
        _winapi.TerminateProcess(self.handle, 1)


@contextmanager
def isolated_desktop(command, cwd, environment, log):
    """Keep FreeCAD's window and Qt input on an unswitched Windows desktop."""
    import msvcrt

    name = "FreeCADPlusHarness-" + uuid.uuid4().hex
    desktop = create_desktop(name, None, None, 0, 0x01FF, None)
    if not desktop:
        raise ct.WinError(ct.get_last_error())
    info = ProcessInfo()
    with open(os.devnull, "rb") as stdin:
        input_handle = msvcrt.get_osfhandle(stdin.fileno())
        output_handle = msvcrt.get_osfhandle(log.fileno())
        startup = StartupInfo(cb=ct.sizeof(StartupInfo), desktop=name, flags=0x100,
                              stdin=input_handle, stdout=output_handle, stderr=output_handle)
        arguments = ct.create_unicode_buffer(subprocess.list2cmdline(command))
        env = ct.create_unicode_buffer("\0".join(f"{key}={value}" for key, value in
                                                   sorted(environment.items(), key=lambda pair: pair[0].upper()))
                                       + "\0")
        try:
            flags = 0x00000004 | 0x00000400 | subprocess.BELOW_NORMAL_PRIORITY_CLASS
            try:
                for handle in (input_handle, output_handle):
                    os.set_handle_inheritable(handle, True)
                if not create_process(command[0], arguments, None, None, True, flags, env, str(cwd),
                                      ct.byref(startup), ct.byref(info)):
                    raise ct.WinError(ct.get_last_error())
            finally:
                for handle in (input_handle, output_handle):
                    os.set_handle_inheritable(handle, False)
            process = DesktopProcess(info)
            try:
                job = WindowsJob(process.pid, bounded=True)
                try:
                    if resume_thread(info.thread) == 0xFFFFFFFF:
                        raise ct.WinError(ct.get_last_error())
                    yield process, job
                finally:
                    job.close()
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait(3)
        finally:
            if info.thread:
                close_handle(info.thread)
            if info.process:
                close_handle(info.process)
            close_desktop(desktop)


def available_memory():
    status = MemoryStatus()
    status.length = ct.sizeof(status)
    if memory_status(ct.byref(status)):
        return status.available_physical
    return None


class WindowsJob:
    def __init__(self, pid, *, bounded=False):
        self.process = open_process(0x0100 | 0x0001 | 0x1000, False, pid)
        if not self.process:
            raise ct.WinError(ct.get_last_error())
        self.handle = create_job(None, None)
        limits = JobLimits()
        limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if bounded:
            limits.basic.flags |= 0x0208  # JOB_OBJECT_LIMIT_JOB_MEMORY | JOB_OBJECT_LIMIT_ACTIVE_PROCESS
            limits.basic.process_limit = 8
            limits.job_memory = 3 * 1024**3
        cpu_rate = (wt.DWORD * 2)(0x5, 2500)  # ENABLE | HARD_CAP, 25 percent
        if (not self.handle or not set_job(self.handle, 9, ct.byref(limits), ct.sizeof(limits))
                or (bounded and not set_job(self.handle, 15, ct.byref(cpu_rate), ct.sizeof(cpu_rate)))
                or not assign_job(self.handle, self.process)):
            error = ct.WinError(ct.get_last_error())
            self.close()
            raise error

    def peak_memory(self):
        counters = ProcessMemory()
        counters.size = ct.sizeof(counters)
        if process_memory(self.process, ct.byref(counters), counters.size):
            return counters.peak_working_set
        return None

    def terminate(self):
        if not terminate_job(self.handle, 1):
            raise ct.WinError(ct.get_last_error())

    def active_processes(self):
        accounting = JobAccounting()
        if not query_job(self.handle, 1, ct.byref(accounting), ct.sizeof(accounting), None):
            raise ct.WinError(ct.get_last_error())
        return accounting.active_processes

    def close(self):
        if self.handle:
            close_handle(self.handle)
        close_handle(self.process)
