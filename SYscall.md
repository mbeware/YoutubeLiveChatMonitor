The Linux kernel exports a comprehensive list of system calls categorized by function, such as process management, synchronization, memory, and file operations. 

Process and Synchronization

Process Control: fork, vfork, clone, execve, exit, exit_group, wait4, waitid, getpid, getppid, getpgrp, setsid, setpgid, getpgid, gettid, nice, acct, prctl, ptrace, kexec_file_load, kexec_load, reboot, set_tid_address, unshare, setns. 
Signals: kill, sigtimedwait, sigaltstack, sigpending, sigprocmask, sigaction, signal, sigsuspend, tgkill, rt_sigqueueinfo, rt_tgsigqueueinfo, rt_sigreturn, rt_sigaction, rt_sigprocmask, rt_sigpending, rt_sigtimedwait, rt_sigsuspend. 
Synchronization: futex (unexported), semget, semctl, semtimedop, semop, mq_open, mq_unlink, mq_timedsend, mq_timedreceive, mq_notify, mq_getsetattr, msgget, msgctl, msgsnd, msgrcv, signalfd4, signalfd, set_robust_list, get_robust_list, restart_syscall. 
Memory and Security

Memory Management: brk, mmap, munmap, mremap, mprotect, pkey_mprotect, pkey_alloc, pkey_free, msync, mincore, madvise, mlock, mlock2, munlock, mlockall, munlockall, memfd_create, mbind, set_mempolicy, migrate_pages, get_mempolicy, move_pages, shmget, shmat, shmdt, shmctl, swapoff, swapon. 
Security/Permissions: setfsuid, setfsgid, capget, capset, seccomp (unexported), add_key, request_key, keyctl. 
File and Data Operations

File I/O: open, openat, openat2, close, read, write, preadv, pwritev, preadv2, pwritev2, readv, writev, lseek, dup, dup2, dup3, pipe, pipe2, copy_file_range, splice, tee, readahead. 
File Control: fcntl, flock, fsync, fdatasync, sync, syncfs, truncate, ftruncate, creat, mknod, access, faccessat, chmod, fchmod, chown, fchown, lchown, fchownat, rename, renameat, renameat2, mkdir, rmdir, link, unlink, symlink, readlink, linkat, symlinkat, readlinkat, mkdirat, mknodat, unlinkat, fchmodat, faccessat. 
Directory/Info: getdents, getdents64, getcwd, chdir, fchdir, chroot, stat, fstat, lstat, newfstatat, statx (unexported), fstatfs, statfs, getxattr, lgetxattr, fgetxattr, listxattr, llistxattr, flistxattr, setxattr, lsetxattr, fsetxattr, removexattr, lremovexattr, fremovexattr, getdtablesize, getpagesize, utime, futimesat, utimensat. 
Network and IPC

Sockets: socket, socketpair, bind, listen, accept, accept4, connect, getsockname, getpeername, send, recv, sendto, recvfrom, sendmsg, recvmsg, sendmmsg, recvmmsg, setsockopt, getsockopt, shutdown, socketcall. 
IPC: ipc (multiplexed on some architectures), perf_event_open, fanotify_init, fanotify_mark.
System and Time

System Info: uname, sysinfo, getcpu, personality, ioctl, sysctl, kcmp, getrandom, membarrier, rseq (unexported), arch_prctl. 
Time: gettimeofday, settimeofday, clock_gettime, clock_settime, clock_getres, clock_nanosleep, nanosleep, timer_create, timer_gettime, timer_settime, timer_delete, timer_getoverrun, timerfd_create, timerfd_settime, timerfd_gettime, getitimer, setitimer, adjtimex, clock_adjtime. 
Other: init_module, finit_module, delete_module (unexported), pivot_root, umount2, mount, lookup_dcookie, name_to_handle_at, open_by_handle_at, fsopen, fspick, fsinfo, open_tree, fsmount, move_mount, inotify_init1, inotify_init, inotify_add_watch, inotify_rm_watch, epoll_create1, epoll_create, epoll_ctl, epoll_wait, epoll_pwait, ppoll, pselect6, select, poll, sched_setscheduler, sched_setparam, sched_setattr, sched_getscheduler, sched_getparam, sched_getattr, sched_setaffinity, sched_getaffinity, sched_yield, sched_get_priority_max, sched_get_priority_min, sched_rr_get_interval, setpriority, getpriority, getrusage, setrlimit, getrlimit, times, vhangup. 
Note that some syscalls are architecture-specific (e.g., arc_gettls, metag_set_tls, riscv_flush_icache) or deprecated/removed in newer kernels. The list above represents syscalls exported by glibc as of kernel 4.19 and later. 



Explain the syscall uname. I want a paragraph that explain the purpose, then 2-3 paragraph that explain how it works internally, followed by a section that explain the source code corresponding to that. FInally, I'd like a sample C program and Python program that use that syscall.

Purpose
The uname (Unix Name) system call is used to retrieve core configuration and identifying details about the underlying operating system and hardware architecture. When an application invokes uname, the operating system populates a user-provided structure (struct utsname) with multiple system attributes, including the kernel name (such as "Linux"), the network node hostname, the kernel release version, its compilation build timestamp, and the machine's hardware architecture identifier (such as "x86_64" or "aarch64"). This system call provides a uniform, highly portable programmatic interface for applications to assert environmental constraints, check feature compatibility, or alter execution paths based on the host operating system without relying on brittle text parsing or raw shell utilities.

Internal Mechanism
When an application invokes the uname function, it does not execute the logic directly within user space; instead, it triggers a hardware instruction (such as syscall on modern x86_64 CPUs) to safely transition execution into kernel space. The CPU switches from user privilege mode (Ring 3) to kernel privilege mode (Ring 0), saves the processor's active register states, and routes execution to the kernel’s central system call handler. This handler inspects the system call number provided in the registers, references the internal system call table, and executes the mapped kernel function—which is modernized in the Linux kernel under the identifier sys_newuname.

Once inside the kernel handler, the operating system evaluates the request against the calling process's operational context rather than querying the physical hardware dynamically. Because modern Linux engines natively support namespaces to isolate specific environments (e.g., inside Docker containers or virtual systems), the information is fetched straight from the calling thread's associated UTS namespace structure. To prevent race conditions or simultaneous modifications to system definitions—like a root administrator concurrently updating the system hostname via sethostname—the kernel acquires a read-only semaphore lock (uts_sem) across the namespace. It then copies the stored strings securely out of the localized tracking struct into a temporary kernel stack buffer.

Finally, because user applications and the kernel operate in completely distinct, isolated virtual memory spaces, the kernel cannot directly write into a memory address passed down by a user space pointer. Doing so could compromise kernel security or induce kernel panics if the application supplies a corrupted or unmapped pointer. To securely traverse this privilege boundary, the kernel relies on a specialized checking routine called copy_to_user(). This method validates the target memory segment permissions, safely flushes the text structures into the application's memory pool, releases the namespace semaphore lock, and pushes a success signal (0) back through the CPU register to resume regular user space thread execution.

Kernel Source Code Analysis
Inside the core Linux kernel implementation (typically located within kernel/sys.c), the code for handling uname mirrors the sequence below:

C
SYSCALL_DEFINE1(newuname, struct new_utsname __user *, name)
{
    struct new_utsname tmp;

    down_read(&uts_sem);
    memcpy(&tmp, utsname(), sizeof(tmp));
    up_read(&uts_sem);

    if (copy_to_user(name, &tmp, sizeof(tmp)))
        return -EFAULT;

    return 0;
}
Code Breakdown
SYSCALL_DEFINE1(newuname, ...): This is a standardized kernel macro used to safely define a system call taking exactly one parameter. It expands into the signature for sys_newuname. The parameter contains the target buffer pointer, decorated with the __user attribute to notify static analysis tools that the memory resides in untrusted user space.

struct new_utsname tmp;: Allocates a temporary storage instance directly on the kernel's execution stack to gather the system properties before transferring them outward.

down_read(&uts_sem) / up_read(&uts_sem): Acts as a read-lock wrapper. Multiple processes can safely call uname at once, but any writes to names (like editing the hostname) will stall until the semaphore is completely cleared.

utsname(): A macro-wrapper that resolves to the current task’s active namespace details structure (current->nsproxy->uts_ns->name).

copy_to_user(name, &tmp, sizeof(tmp)): Safely bridges kernel space and user space. It evaluates if name is a writeable memory page belonging to the actual process. If validation fails, it breaks cleanly.

return -EFAULT: If memory copying fails, it bubbles up a negative Bad Address flag (-EFAULT). The standard C library wrapper interprets negative returns, configures the global errno tracker, and returns a standard -1 abstraction to user code.

Implementation Examples
C Implementation
The standard C implementation requires the <sys/utsname.h> header file, which specifies the data buffer structure for catching the kernel payload.

C
#include <stdio.h>
#include <sys/utsname.h>

int main() {
    struct utsname sys_info;

    // Execute the system call via its glibc wrapper
    if (uname(&sys_info) != 0) {
        perror("System call uname failed");
        return 1;
    }

    // Display the populated strings from the system struct
    printf("Operating System: %s\n", sys_info.sysname);
    printf("Network Hostname: %s\n", sys_info.nodename);
    printf("Kernel Release:   %s\n", sys_info.release);
    printf("Kernel Version:   %s\n", sys_info.version);
    printf("Hardware Arch:    %s\n", sys_info.machine);

    return 0;
}
Python Implementation
Python wraps this interaction through its built-in os module, turning the standard underlying POSIX structure into a structured named tuple.

Python
import os

def fetch_system_details():
    try:
        # Request the system parameters using the OS module wrapper
        system_metadata = os.uname()
        
        # Access fields using standard object-attribute layout
        print(f"Operating System: {system_metadata.sysname}")
        print(f"Network Hostname: {system_metadata.nodename}")
        print(f"Kernel Release:   {system_metadata.release}")
        print(f"Kernel Version:   {system_metadata.version}")
        print(f"Hardware Arch:    {system_metadata.machine}")
        
    except AttributeError:
        # Handle environments where POSIX uname doesn't natively exist (e.g. Windows)
        print("The os.uname() system call interface is unavailable on this platform.")

if __name__ == "__main__":
    fetch_system_details()