# Miyoo Flip

[RK3566](../soc/rk3566.md), 1 GB RAM, 640x480. The Miyoo Mini Flip is a different
device.

## Controls

- The built-in controls are `MIYOO Player1` at `/dev/input/event5`.
- The printed labels follow Nintendo: `face.south` is B, `face.east` is A.

## Kernel

The vendor kernel is 5.10.160. It reports PROT_NONE accesses from multithreaded
processes as `SEGV_MAPERR`, while other measured kernels and single-threaded tests
report `SEGV_ACCERR`. A SIGSEGV handler that pages memory must match the address
against its own pages instead of trusting `si_code`. Test it with a second thread
running.

Under memory thrash, SSH connections drop or stall. Wrap remote calls in `timeout`, retry
only those that are safe to repeat, and fetch run output as one archive. After a dropped
launch, install or input call, check the device's state first.

## Firmware

- [SpruceOS](../cfw/spruce.md), measured on 4.1.2 to 4.6.0.

Sources: [hardware research](https://github.com/Zetarancio/Miyoo-Flip-Mainline-Linux-Reverse-Engineering),
[Surwish Miyoo Flip adaptation](https://github.com/Surwish/Surwish-Miyoo-Flip).
