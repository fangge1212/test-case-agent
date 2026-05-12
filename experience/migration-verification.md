# Migration verification techniques

## Checking parallel connections
- Use `ss -tnp` on both source and destination to verify the number of
  established connections matches --parallel-connections
- Expected: N TCP connections between source:49152+ and dest:49152+ range
- Can also use `netstat -tnp | grep qemu | wc -l` on older systems

## Monitoring migration progress
- Use `virsh domjobinfo <domain>` to check migration progress and parallel channels in use
- QEMU monitor: `info migrate` shows multifd channels active

## Common pitfalls
- Parallel migration silently falls back to single connection if QEMU < 5.0
- Tunnelled transport (--tunnelled) disables parallel migration entirely
- Compression + parallel can cause CPU spikes on source host
- Parallel connections share the same bandwidth limit (--bandwidth) unless configured per-channel

## Performance expectations
- 2-4 channels typically gives 1.5-3x throughput improvement
- Diminishing returns beyond 8-16 channels due to network/CPU overhead
- Compression + parallel: consider CPU bottleneck before adding more channels
