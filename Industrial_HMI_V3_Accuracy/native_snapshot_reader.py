"""Read the atomically replaced snapshot through a share-delete Windows handle."""
import os
from pathlib import Path
from operations import EvidenceError

def read_snapshot_bytes(path,limit=128000):
    p=Path(path)
    if os.name!="nt":
        with p.open("rb") as f:
            data=f.read(limit+1)
        if len(data)>limit:raise EvidenceError("Snapshot size limit")
        return data
    import ctypes
    from ctypes import wintypes
    k=ctypes.WinDLL("kernel32",use_last_error=True)
    create=k.CreateFileW
    create.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE]
    create.restype=wintypes.HANDLE
    getsize=k.GetFileSizeEx;getsize.argtypes=[wintypes.HANDLE,ctypes.POINTER(ctypes.c_longlong)];getsize.restype=wintypes.BOOL
    read=k.ReadFile;read.argtypes=[wintypes.HANDLE,ctypes.c_void_p,wintypes.DWORD,ctypes.POINTER(wintypes.DWORD),ctypes.c_void_p];read.restype=wintypes.BOOL
    close=k.CloseHandle;close.argtypes=[wintypes.HANDLE];close.restype=wintypes.BOOL
    # FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE. Never request write access.
    handle=create(str(p),0x80000000,7,None,3,0x80,None)
    if handle==ctypes.c_void_p(-1).value:raise ctypes.WinError(ctypes.get_last_error())
    try:
        size=ctypes.c_longlong()
        if not getsize(handle,ctypes.byref(size)):raise ctypes.WinError(ctypes.get_last_error())
        if not 0<=size.value<=limit:raise EvidenceError("Snapshot size limit")
        buf=ctypes.create_string_buffer(max(1,size.value));n=wintypes.DWORD()
        if size.value and not read(handle,buf,size.value,ctypes.byref(n),None):raise ctypes.WinError(ctypes.get_last_error())
        if n.value!=size.value:raise OSError("Incomplete native snapshot")
        return buf.raw[:n.value]
    finally:
        close(handle)
