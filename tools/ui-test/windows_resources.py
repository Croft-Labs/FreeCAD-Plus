# SPDX-License-Identifier: LGPL-2.1-or-later
"""Measure host headroom and contain the Windows GUI process and its children."""

import ctypes as ct
from ctypes import wintypes as wt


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


def available_memory():
    status = MemoryStatus()
    status.length = ct.sizeof(status)
    if memory_status(ct.byref(status)):
        return status.available_physical
    return None


class WindowsJob:
    def __init__(self, pid):
        self.process = open_process(0x0100 | 0x0001 | 0x1000, False, pid)
        if not self.process:
            raise ct.WinError(ct.get_last_error())
        self.handle = create_job(None, None)
        limits = JobLimits()
        limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if (not self.handle or not set_job(self.handle, 9, ct.byref(limits), ct.sizeof(limits))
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
