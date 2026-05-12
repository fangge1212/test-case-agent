# Test Plan: parallel-migration

**Summary:** Test plan for parallel-migration — 41 test cases across multiple categories.

---

## TC-PA-001: Verify parallel migration with default settings

- **Category:** Functional
- **Priority:** P0
- **Description:** Verify that a VM can be successfully migrated using parallel migration with default parallel connections (e.g., 2 or 3) and default bandwidth.

**Preconditions:**
- Two hosts in a cluster with shared storage
- A running VM on source host
- libvirt with parallel migration support enabled

**Steps:**
1. Initiate migration with --parallel flag and default connections
2. Monitor migration progress via virsh domjobinfo
3. Wait for migration to complete

**Expected Results:**
- Migration completes successfully
- VM is running on destination host
- No data corruption or VM downtime beyond acceptable threshold
- Parallel connections are utilized as per default

**Cleanup:**
- Remove VM from destination host if not needed
- Reset any bandwidth limits to default

**Automation Notes:** Use virsh migrate --live --parallel --parallel-connections 3 <domain> qemu+ssh://dest/system

---

## TC-PA-002: Verify parallel migration with explicit parallel connection count

- **Category:** Functional
- **Priority:** P1
- **Description:** Verify that setting --parallel-connections to a valid value (e.g., 4) works correctly and speeds up migration.

**Preconditions:**
- Two hosts in a cluster with shared storage
- A running VM with moderate memory (e.g., 4GB)
- Network capable of handling multiple connections

**Steps:**
1. Initiate migration with --parallel --parallel-connections 4
2. Observe migration speed and parallelism in domjobinfo
3. Complete migration

**Expected Results:**
- Migration completes successfully
- Multiple parallel connections are established (visible in domjobinfo)
- Migration time is less than or equal to non-parallel migration for same VM

**Cleanup:**
- Remove VM from destination host

**Automation Notes:** Compare migration time with --parallel-connections 1 to validate speedup

---

## TC-PA-003: Verify parallel migration with compression enabled

- **Category:** Functional
- **Priority:** P1
- **Description:** Verify that parallel migration works correctly when combined with compression (--compressed).

**Preconditions:**
- Two hosts in a cluster with shared storage
- A running VM with compressible memory (e.g., idle VM with free memory)
- Compression support enabled in libvirt/QEMU

**Steps:**
1. Initiate migration with --parallel --compressed
2. Monitor migration progress
3. Verify compression statistics in domjobinfo

**Expected Results:**
- Migration completes successfully
- Compression is active (compression ratio > 0 in domjobinfo)
- Parallel connections work alongside compression without errors

**Cleanup:**
- Remove VM from destination host

**Automation Notes:** Check for 'compression' and 'parallel' flags in migration statistics

---

## TC-PA-004: Verify parallel migration with auto-converge enabled

- **Category:** Functional
- **Priority:** P1
- **Description:** Verify that parallel migration works correctly when auto-converge is enabled to handle dirty page rate.

**Preconditions:**
- Two hosts in a cluster with shared storage
- A running VM with high memory write rate (e.g., stress tool writing to memory)
- Auto-converge support enabled

**Steps:**
1. Start a memory stress workload inside the VM
2. Initiate migration with --parallel --auto-converge
3. Monitor convergence and migration completion

**Expected Results:**
- Migration completes successfully
- Auto-converge throttles vCPUs as needed
- Parallel connections remain active during convergence

**Cleanup:**
- Stop stress workload
- Remove VM from destination host

**Automation Notes:** Use 'stress --vm 2 --vm-bytes 2G' inside VM to generate dirty pages

---

## TC-PA-005: Verify parallel migration with post-copy mode

- **Category:** Functional
- **Priority:** P1
- **Description:** Verify that parallel migration works correctly in post-copy mode.

**Preconditions:**
- Two hosts in a cluster with shared storage
- A running VM
- Post-copy migration support enabled

**Steps:**
1. Initiate migration with --parallel --post-copy
2. Allow pre-copy phase to start, then switch to post-copy
3. Monitor post-copy page faults and completion

**Expected Results:**
- Migration switches to post-copy mode successfully
- VM remains responsive during post-copy phase
- Migration completes with all memory transferred via post-copy

**Cleanup:**
- Remove VM from destination host

**Automation Notes:** Use --post-copy option; verify via domjobinfo that phase changes to 'post-copy'

---

## TC-PA-006: Verify parallel migration with bandwidth limit set to minimum

- **Category:** Functional
- **Priority:** P2
- **Description:** Verify that parallel migration respects a minimum bandwidth limit (1 MB/s) and still completes.

**Preconditions:**
- Two hosts in a cluster with shared storage
- A running VM with small memory (e.g., 512MB) to avoid timeout
- Bandwidth limiting support

**Steps:**
1. Initiate migration with --parallel --bandwidth 1
2. Monitor bandwidth usage in domjobinfo
3. Wait for migration to complete (may take longer)

**Expected Results:**
- Migration completes successfully
- Bandwidth usage does not exceed 1 MB/s per connection or total
- Parallel connections are still established

**Cleanup:**
- Remove VM from destination host
- Reset bandwidth limit to default

**Automation Notes:** Set a long timeout; verify bandwidth via 'virsh domjobinfo <domain>'

---

## TC-PA-007: Parallel migration with minimum bandwidth (1 MB/s) and maximum parallelism (16 connections)

- **Category:** Boundary
- **Priority:** P1
- **Description:** Verify parallel migration behavior when bandwidth is set to the minimum allowed value (1 MB/s) and the number of parallel connections is set to the maximum (16). This tests the system's ability to handle extreme resource constraints with high parallelism.

**Preconditions:**
- Two running VMs on different hosts in the same cluster
- Source host has limited network bandwidth (1 MB/s) configured for migration
- QEMU version supports --parallel-connections up to 16

**Steps:**
1. Set migration bandwidth to 1 MB/s on the source host
2. Initiate parallel migration with --parallel-connections=16
3. Monitor migration progress and throughput
4. Wait for migration to complete or timeout

**Expected Results:**
- Migration proceeds without immediate failure
- Throughput is capped at approximately 1 MB/s
- Migration completes successfully within a reasonable time (or fails gracefully if timeout is exceeded)
- No data corruption on the destination VM

**Cleanup:**
- Reset migration bandwidth to default
- Verify source VM is shut down and destination VM is running
- Remove any temporary migration state files

**Automation Notes:** Use QMP commands to set bandwidth and monitor migration. Set a generous timeout (e.g., 10 minutes) to account for slow migration.

---

## TC-PA-008: Parallel migration with maximum bandwidth (unlimited) and minimum parallelism (1 connection)

- **Category:** Boundary
- **Priority:** P1
- **Description:** Verify parallel migration behavior when bandwidth is unlimited and only 1 parallel connection is used. This tests the boundary where parallelism is minimal but bandwidth is maximal.

**Preconditions:**
- Two running VMs on different hosts in the same cluster
- Source host has unlimited bandwidth for migration
- QEMU version supports --parallel-connections=1

**Steps:**
1. Set migration bandwidth to 0 (unlimited) on the source host
2. Initiate parallel migration with --parallel-connections=1
3. Monitor migration progress and throughput
4. Wait for migration to complete

**Expected Results:**
- Migration uses only 1 parallel connection
- Throughput is not artificially limited
- Migration completes successfully
- No performance degradation compared to non-parallel migration

**Cleanup:**
- Reset migration bandwidth to default
- Verify destination VM is running
- Clean up any migration logs

**Automation Notes:** Compare migration time with a non-parallel migration under the same conditions to ensure no regression.

---

## TC-PA-009: Parallel migration with zero downtime (--downtime-limit=0) and multiple connections

- **Category:** Boundary
- **Priority:** P2
- **Description:** Verify parallel migration behavior when the downtime limit is set to 0 (aggressive zero-downtime requirement) with multiple parallel connections. This tests the boundary of the downtime parameter.

**Preconditions:**
- Two running VMs on different hosts in the same cluster
- VM has moderate memory pressure (e.g., 50% utilization)
- QEMU version supports --downtime-limit and --parallel-connections

**Steps:**
1. Set migration downtime limit to 0 ms
2. Initiate parallel migration with --parallel-connections=4
3. Monitor migration progress and actual downtime
4. Wait for migration to complete

**Expected Results:**
- Migration attempts to achieve zero downtime
- Actual downtime is as close to 0 as possible (may be slightly higher due to overhead)
- Migration completes successfully or fails gracefully if zero downtime is unachievable
- No VM crash or data loss

**Cleanup:**
- Reset downtime limit to default
- Verify destination VM is running
- Check VM logs for any errors

**Automation Notes:** Use QMP to set downtime-limit. Measure actual downtime using guest agent or network ping.

---

## TC-PA-010: Parallel migration with maximum parallel connections (16) and large VM memory (256 GB)

- **Category:** Boundary
- **Priority:** P1
- **Description:** Verify parallel migration behavior when the maximum number of parallel connections (16) is used with a large memory VM (256 GB). This tests the boundary of parallelism with high memory pressure.

**Preconditions:**
- Two hosts with sufficient network bandwidth (e.g., 10 Gbps)
- VM with 256 GB RAM and active workload (e.g., memory-intensive application)
- QEMU version supports --parallel-connections=16

**Steps:**
1. Start a memory-intensive workload on the source VM
2. Initiate parallel migration with --parallel-connections=16
3. Monitor migration progress, throughput, and memory dirtying rate
4. Wait for migration to complete

**Expected Results:**
- All 16 parallel connections are utilized
- Migration completes within a reasonable time (e.g., less than 30 minutes)
- No excessive memory pressure or thrashing
- Destination VM resumes correctly with the workload intact

**Cleanup:**
- Stop the workload on the destination VM
- Verify data integrity
- Reset any custom migration settings

**Automation Notes:** Use a memory-benchmark tool to generate consistent memory pressure. Monitor network utilization to confirm all connections are active.

---

## TC-PA-011: Parallel migration with minimum parallel connections (1) and maximum bandwidth (unlimited) during post-copy

- **Category:** Boundary
- **Priority:** P2
- **Description:** Verify parallel migration behavior when post-copy is used with only 1 parallel connection and unlimited bandwidth. This tests the boundary of parallelism in post-copy mode.

**Preconditions:**
- Two running VMs on different hosts in the same cluster
- Source host has unlimited bandwidth
- QEMU version supports post-copy and --parallel-connections=1

**Steps:**
1. Set migration bandwidth to 0 (unlimited)
2. Initiate parallel migration with --parallel-connections=1 and --postcopy
3. Monitor migration progress, especially during the post-copy phase
4. Wait for migration to complete

**Expected Results:**
- Post-copy migration uses only 1 parallel connection
- Unlimited bandwidth is available for page faults
- Migration completes successfully
- No excessive page fault latency

**Cleanup:**
- Reset bandwidth to default
- Verify destination VM is running
- Clean up any post-copy state

**Automation Notes:** Monitor page fault latency during post-copy phase. Compare with multi-connection post-copy for reference.

---

## TC-PA-012: Parallel migration with zero bandwidth (0 MB/s) and default parallelism

- **Category:** Boundary
- **Priority:** P2
- **Description:** Verify parallel migration behavior when bandwidth is set to 0 (unlimited) but the system interprets 0 as 'no bandwidth limit'. This tests the boundary of the bandwidth parameter interpretation.

**Preconditions:**
- Two running VMs on different hosts in the same cluster
- Source host has no explicit bandwidth limit
- QEMU version supports bandwidth setting via QMP

**Steps:**
1. Set migration bandwidth to 0 MB/s via QMP (interpreted as unlimited)
2. Initiate parallel migration with default parallelism (e.g., 2 or 4)
3. Monitor migration progress and throughput
4. Wait for migration to complete

**Expected Results:**
- Bandwidth is not artificially limited (throughput matches network capacity)
- Migration uses default number of parallel connections
- Migration completes successfully
- No unexpected behavior due to bandwidth=0

**Cleanup:**
- Reset bandwidth to default
- Verify destination VM is running
- Check network utilization logs

**Automation Notes:** Ensure the test environment has sufficient network capacity to avoid false positives. Document the interpretation of bandwidth=0 in the test report.

---

## TC-PA-013: Parallel migration with pre-copy and compression on shared storage

- **Category:** Config
- **Priority:** P0
- **Description:** Verify that parallel migration works correctly when combined with pre-copy migration and compression on shared storage.

**Preconditions:**
- Two hosts in a cluster with shared storage (e.g., NFS, iSCSI)
- A running VM on host A with memory-intensive workload
- libvirt and QEMU with parallel migration support enabled

**Steps:**
1. Initiate migration from host A to host B with: --live --parallel --parallel-connections=3 --compressed --compression-mt --compression-level=1
2. Monitor migration progress via 'virsh domjobinfo'
3. Wait for migration to complete
4. Verify VM state on host B

**Expected Results:**
- Migration completes successfully
- VM continues running on host B with no data loss
- Compression is active during migration (check QEMU logs or stats)
- Parallel connections are utilized (verify via migration statistics)

**Cleanup:**
- Power off the VM on host B
- Remove any temporary migration artifacts

**Automation Notes:** Use virsh migrate with --verbose flag; capture job statistics before and after migration.

---

## TC-PA-014: Parallel migration with post-copy and compression on non-shared storage

- **Category:** Config
- **Priority:** P1
- **Description:** Verify that parallel migration works with post-copy mode and compression when storage is not shared between hosts.

**Preconditions:**
- Two hosts with local storage only (no shared storage)
- A running VM on host A with active I/O
- libvirt and QEMU supporting post-copy and parallel migration

**Steps:**
1. Initiate migration from host A to host B with: --live --parallel --parallel-connections=2 --postcopy --compressed --compression-mt
2. Monitor migration progress; verify post-copy switch happens after memory pre-copy phase
3. Wait for migration to complete
4. Verify VM state and disk contents on host B

**Expected Results:**
- Migration completes successfully
- Post-copy phase activates after pre-copy threshold
- Compression is applied during both pre-copy and post-copy phases
- VM remains responsive during post-copy phase
- Disk data is fully transferred to host B

**Cleanup:**
- Shut down VM on host B
- Clean up any temporary storage files

**Automation Notes:** Use --postcopy --postcopy-bandwidth to control post-copy bandwidth; monitor with domjobinfo for post-copy state.

---

## TC-PA-015: Parallel migration with post-copy only (no compression) on non-shared storage

- **Category:** Config
- **Priority:** P1
- **Description:** Verify that parallel migration works with post-copy mode alone (without compression) on non-shared storage to isolate post-copy behavior.

**Preconditions:**
- Two hosts with local storage only
- A running VM on host A with moderate memory usage
- libvirt and QEMU supporting post-copy and parallel migration

**Steps:**
1. Initiate migration from host A to host B with: --live --parallel --parallel-connections=4 --postcopy
2. Monitor migration progress; confirm post-copy phase starts
3. Simulate a network interruption during post-copy (optional stress test)
4. Wait for migration to complete
5. Verify VM state on host B

**Expected Results:**
- Migration completes successfully
- Post-copy phase is clearly visible in migration statistics
- VM continues to run on host B without corruption
- No compression artifacts or errors in logs

**Cleanup:**
- Power off VM on host B
- Remove any residual disk images

**Automation Notes:** Use --postcopy --postcopy-bandwidth=100M to limit post-copy bandwidth; check for post-copy specific events in QEMU monitor.

---

## TC-PA-016: Parallel migration with pre-copy and compression on non-shared storage

- **Category:** Config
- **Priority:** P0
- **Description:** Verify that parallel migration with pre-copy and compression works correctly when storage is not shared between hosts.

**Preconditions:**
- Two hosts with local storage only
- A running VM on host A with a large disk image and memory workload
- libvirt and QEMU with parallel migration and compression support

**Steps:**
1. Initiate migration from host A to host B with: --live --parallel --parallel-connections=3 --compressed --compression-mt --compression-level=9
2. Monitor migration progress and bandwidth usage
3. Wait for migration to complete
4. Verify VM state and disk integrity on host B

**Expected Results:**
- Migration completes successfully
- Compression is active and reduces data transfer size
- Parallel connections are used to speed up transfer
- VM remains operational throughout migration
- Disk data is fully migrated to host B

**Cleanup:**
- Shut down VM on host B
- Remove temporary storage files

**Automation Notes:** Use --copy-storage-all for non-shared storage; monitor compression ratio via migration statistics.

---

## TC-PA-017: Parallel migration with post-copy and compression on shared storage

- **Category:** Config
- **Priority:** P2
- **Description:** Verify that parallel migration with post-copy and compression works on shared storage, ensuring post-copy behavior is correct even when storage is shared.

**Preconditions:**
- Two hosts in a cluster with shared storage (e.g., NFS, iSCSI)
- A running VM on host A with memory-intensive workload
- libvirt and QEMU supporting post-copy and parallel migration

**Steps:**
1. Initiate migration from host A to host B with: --live --parallel --parallel-connections=2 --postcopy --compressed --compression-mt
2. Monitor migration progress; verify post-copy phase starts
3. Wait for migration to complete
4. Verify VM state on host B

**Expected Results:**
- Migration completes successfully
- Post-copy phase activates as expected
- Compression is applied during memory transfer
- No storage-related errors since storage is shared
- VM continues running on host B

**Cleanup:**
- Power off VM on host B
- No storage cleanup needed (shared storage)

**Automation Notes:** Since storage is shared, --copy-storage-all is not needed; focus on memory migration statistics.

---

## TC-PA-018: Parallel migration fails when source host becomes unreachable mid-migration

- **Category:** Error
- **Priority:** P0
- **Description:** Verify that parallel migration handles the failure gracefully when the source host becomes unreachable during the migration process, ensuring no data corruption and proper cleanup.

**Preconditions:**
- Two hosts (source and destination) with libvirt and QEMU installed
- A running VM on the source host with memory size >= 4GB
- Network connectivity between hosts
- Parallel migration enabled with --parallel --parallel-connections 3

**Steps:**
1. Initiate parallel migration of the VM from source to destination using virsh migrate --live --parallel --parallel-connections 3
2. During migration (e.g., after 30% progress), simulate network failure by disconnecting the source host's network interface
3. Wait for migration timeout or failure detection
4. Check the state of the VM on both hosts

**Expected Results:**
- Migration fails with a clear error message indicating loss of connection to source host
- VM on source host remains in a consistent state (not corrupted)
- No orphaned VM or resources on the destination host
- VM can be resumed or restarted on the source host after network restoration

**Cleanup:**
- Restore network connectivity on source host
- Destroy any leftover VM processes on destination host
- Verify source VM is operational

**Automation Notes:** Use network namespaces or iptables to simulate network failure. Monitor migration progress via virsh domjobinfo.

---

## TC-PA-019: Parallel migration fails due to insufficient disk space on destination host

- **Category:** Error
- **Priority:** P1
- **Description:** Verify that parallel migration fails gracefully when the destination host does not have enough disk space to accommodate the VM's storage, and that appropriate error is reported.

**Preconditions:**
- Two hosts with libvirt installed
- A running VM with a disk image of size 10GB on source host
- Destination host has less than 10GB free space on the storage pool
- Parallel migration enabled

**Steps:**
1. Attempt to migrate the VM using parallel migration with --parallel --parallel-connections 2
2. Observe the migration process and error output
3. Check the destination host for any partial files or leftover resources

**Expected Results:**
- Migration fails with an error indicating 'No space left on device' or similar disk space error
- No partial or corrupted disk images remain on the destination host
- Source VM remains unchanged and operational
- Error message is clear and actionable

**Cleanup:**
- Remove any temporary files created on destination host
- Ensure source VM is still running and can be shut down cleanly

**Automation Notes:** Use a small disk image and fill the destination storage pool to near capacity. Verify cleanup with 'virsh vol-list'.

---

## TC-PA-020: Parallel migration fails when destination host runs incompatible QEMU version

- **Category:** Error
- **Priority:** P1
- **Description:** Verify that parallel migration fails with a clear error when the destination host runs a QEMU version that is incompatible with the source host's QEMU version.

**Preconditions:**
- Two hosts with libvirt installed
- Source host runs QEMU version X, destination host runs QEMU version Y where Y is known to be incompatible (e.g., major version difference)
- A running VM on source host
- Parallel migration enabled

**Steps:**
1. Initiate parallel migration using virsh migrate --live --parallel
2. Observe the migration attempt and error output
3. Check libvirt logs on both hosts for detailed error messages

**Expected Results:**
- Migration fails with an error indicating QEMU version incompatibility (e.g., 'Target QEMU version mismatch' or 'Migration is not supported')
- No changes are made to the destination host
- Source VM continues to run normally
- Error message clearly states the version mismatch

**Cleanup:**
- Ensure source VM is still running
- No cleanup needed on destination host as no resources were allocated

**Automation Notes:** Use two different QEMU packages (e.g., qemu-6.2 vs qemu-7.0). Check compatibility matrix beforehand.

---

## TC-PA-021: Parallel migration fails when --parallel-connections exceeds maximum supported value

- **Category:** Error
- **Priority:** P2
- **Description:** Verify that specifying an excessively high number of parallel connections results in a graceful failure with an informative error message.

**Preconditions:**
- Two hosts with libvirt installed
- A running VM on source host
- Knowledge of the maximum supported parallel connections (e.g., 16 or 32)

**Steps:**
1. Attempt to migrate the VM with --parallel --parallel-connections 100 (or a value clearly exceeding the maximum)
2. Observe the error output from virsh
3. Check libvirt logs for any additional details

**Expected Results:**
- Migration fails immediately with an error such as 'Invalid argument: parallel-connections value 100 exceeds maximum supported value'
- No migration process is started
- Source VM remains unaffected
- Error message indicates the valid range for parallel-connections

**Cleanup:**
- No cleanup required as migration did not start

**Automation Notes:** Determine the maximum value from QEMU source or documentation. Test with values like 0, negative, and very large numbers.

---

## TC-PA-022: Parallel migration fails when VM is paused or has active I/O errors during migration

- **Category:** Error
- **Priority:** P1
- **Description:** Verify that parallel migration handles the case where the VM enters a paused state due to I/O errors during the migration process, ensuring proper error reporting and VM state preservation.

**Preconditions:**
- Two hosts with libvirt installed
- A running VM on source host with a disk that can be forced into I/O error (e.g., using device mapper or fault injection)
- Parallel migration enabled with --parallel --parallel-connections 2

**Steps:**
1. Start parallel migration of the VM
2. During migration, induce an I/O error on the VM's disk (e.g., by detaching the backing storage or using blkdebug)
3. Observe the VM state and migration progress
4. Check the error output from virsh and libvirt logs

**Expected Results:**
- Migration fails or pauses with an error indicating I/O failure
- VM on source host is paused (not destroyed) due to I/O error
- VM can be resumed after fixing the I/O issue
- No data corruption on the source VM's disk

**Cleanup:**
- Fix the I/O error on the source disk
- Resume the VM on the source host
- Verify VM is operational

**Automation Notes:** Use QEMU's blkdebug or a custom block device to inject errors. Monitor VM state with 'virsh domstate'.

---

## TC-PA-023: Parallel migration fails when authentication credentials are invalid on destination host

- **Category:** Error
- **Priority:** P2
- **Description:** Verify that parallel migration fails with an authentication error when the source host cannot authenticate to the destination host's libvirt daemon.

**Preconditions:**
- Two hosts with libvirt installed
- Destination host configured with SASL or TLS authentication
- Source host has incorrect or missing credentials for the destination
- A running VM on source host
- Parallel migration enabled

**Steps:**
1. Attempt to migrate the VM using parallel migration to the destination URI (e.g., qemu+tcp://dest/system)
2. Observe the error output from virsh
3. Check authentication logs on the destination host

**Expected Results:**
- Migration fails with an authentication error (e.g., 'authentication failed' or 'access denied')
- No migration data is transferred
- Source VM remains running
- Error message indicates the authentication failure reason

**Cleanup:**
- No cleanup needed as migration did not start
- Optionally restore correct credentials for future tests

**Automation Notes:** Set up SASL on destination with a test user, then attempt migration with wrong password or no credentials. Use 'virsh -c' to specify the destination URI.

---

## TC-PA-024: Throughput scaling with parallel connections (pre-copy)

- **Category:** Perf
- **Priority:** P0
- **Description:** Measure migration throughput and total time for a 4GB VM using 1, 2, 4, 8, and 16 parallel connections under pre-copy. Verify throughput scales linearly up to 8 connections.

**Preconditions:**
- Two hosts with 25GbE network, no bandwidth limit
- Source VM with 4GB RAM, idle workload
- libvirt with parallel migration support

**Steps:**
1. Start VM on source host
2. For each N in [1, 2, 4, 8, 16]:
3.   Run migration with --parallel-connections=N --bandwidth=0
4.   Record total migration time and throughput from qemu-monitor
5.   Reset VM state between runs

**Expected Results:**
- Throughput increases with N up to 8 connections
- Throughput at N=16 is not lower than N=8
- Total migration time decreases monotonically up to N=8

**Cleanup:**
- Destroy migrated VM
- Reset network configuration

**Automation Notes:** Use perf script to collect qemu migration stats; plot throughput vs connections

---

## TC-PA-025: Overhead of parallel migration vs serial migration

- **Category:** Perf
- **Priority:** P0
- **Description:** Compare CPU overhead and memory dirtying rate during parallel migration (--parallel-connections=4) vs serial migration for a write-intensive VM.

**Preconditions:**
- Two hosts with 10GbE network
- Source VM with 8GB RAM, running fio write workload (4KB random writes, 50% dirty rate)
- perf or libvirt stats enabled

**Steps:**
1. Start VM with write workload
2. Run serial migration (no --parallel), record host CPU usage and dirty rate
3. Reset VM, run parallel migration with --parallel-connections=4
4. Record same metrics
5. Compare CPU utilization and migration time

**Expected Results:**
- Parallel migration completes faster than serial
- Host CPU overhead for parallel migration is < 20% higher than serial
- Dirty rate does not increase significantly during parallel migration

**Cleanup:**
- Stop fio workload
- Destroy migrated VM

**Automation Notes:** Use sar or libvirt domstats to collect CPU; use qemu 'query-migrate' for dirty rate

---

## TC-PA-026: Scaling with VM memory size under parallel migration

- **Category:** Perf
- **Priority:** P1
- **Description:** Measure migration time for VMs with 1GB, 4GB, 16GB, and 64GB RAM using fixed 4 parallel connections. Verify sub-linear scaling of migration time with memory size.

**Preconditions:**
- Two hosts with 25GbE network, no bandwidth limit
- Source VMs with varying RAM sizes, idle workload
- libvirt with parallel migration support

**Steps:**
1. For each VM size [1GB, 4GB, 16GB, 64GB]:
2.   Start VM on source host
3.   Run migration with --parallel-connections=4 --bandwidth=0
4.   Record total migration time and throughput
5.   Reset environment

**Expected Results:**
- Migration time increases sub-linearly with memory size
- Throughput remains stable across all VM sizes
- No migration failures due to memory size

**Cleanup:**
- Destroy all migrated VMs

**Automation Notes:** Use libvirt domain XML to define memory; ensure sufficient host RAM for 64GB VM

---

## TC-PA-027: Impact of bandwidth limiting on parallel migration throughput

- **Category:** Perf
- **Priority:** P1
- **Description:** Measure migration time and throughput for a 4GB VM with 4 parallel connections under bandwidth limits of 100MB/s, 500MB/s, 1GB/s, and unlimited. Verify bandwidth cap is honored per connection.

**Preconditions:**
- Two hosts with 25GbE network
- Source VM with 4GB RAM, idle workload
- libvirt with parallel migration and bandwidth control

**Steps:**
1. Start VM on source host
2. For each bandwidth limit [100MB/s, 500MB/s, 1GB/s, 0 (unlimited)]:
3.   Run migration with --parallel-connections=4 --bandwidth=<limit>
4.   Record total migration time and per-connection throughput from qemu
5.   Reset VM state

**Expected Results:**
- Total throughput does not exceed bandwidth limit * 4
- Migration time decreases as bandwidth limit increases
- Per-connection throughput is roughly equal

**Cleanup:**
- Destroy migrated VM

**Automation Notes:** Use qemu HMP 'info migrate' to get per-channel stats; verify bandwidth cap with iperf on migration network

---

## TC-PA-028: Parallel migration overhead with compression enabled

- **Category:** Perf
- **Priority:** P2
- **Description:** Measure CPU overhead and migration time for parallel migration (4 connections) with and without zlib compression (compress-level=1) for a 4GB VM with compressible data (zero pages).

**Preconditions:**
- Two hosts with 10GbE network
- Source VM with 4GB RAM, 80% zero-filled pages (preallocated via qemu-img)
- libvirt with parallel migration and compression support

**Steps:**
1. Start VM with zero-filled memory
2. Run parallel migration (4 connections) without compression, record CPU and time
3. Reset VM, run parallel migration with --compress --compress-level=1
4. Record same metrics
5. Compare results

**Expected Results:**
- Compression reduces migration time by at least 30% for zero-filled data
- CPU overhead with compression is < 50% higher than without
- No migration failure

**Cleanup:**
- Destroy migrated VM

**Automation Notes:** Use qemu-img create -f qcow2 with preallocation=metadata; use sar for CPU

---

## TC-PA-029: Parallel migration scaling with concurrent VM migrations

- **Category:** Perf
- **Priority:** P2
- **Description:** Measure total throughput and completion time when migrating 2, 4, and 8 VMs simultaneously (each 2GB RAM, 2 parallel connections) between two hosts.

**Preconditions:**
- Two hosts with 40GbE network, no bandwidth limit
- 8 VMs with 2GB RAM each, idle workload, on source host
- libvirt with parallel migration support

**Steps:**
1. Start all VMs on source host
2. For each N in [2, 4, 8]:
3.   Initiate parallel migration for N VMs simultaneously (each with --parallel-connections=2)
4.   Record total wall-clock time until all N migrations complete
5.   Record aggregate throughput from all migrations
6.   Reset all VMs to source host

**Expected Results:**
- Total wall-clock time increases sub-linearly with N
- Aggregate throughput scales up to network capacity
- No migration failures due to resource contention

**Cleanup:**
- Destroy all migrated VMs
- Reset network configuration

**Automation Notes:** Use libvirt parallel migration API; use parallel SSH to start migrations; collect stats via virsh domjobinfo

---

## TC-PA-030: Parallel migration between two different minor versions of QEMU (e.g., 8.0 -> 8.1)

- **Category:** Compat
- **Priority:** P1
- **Description:** Verify that parallel migration works correctly when source and target hosts run different minor versions of QEMU/KVM (e.g., 8.0.0 and 8.1.0). This ensures forward/backward compatibility of the parallel migration feature across minor releases.

**Preconditions:**
- Two hosts: Host A with QEMU 8.0.0, Host B with QEMU 8.1.0
- Both hosts have libvirt and a shared storage backend (e.g., NFS)
- A running VM on Host A with 4 vCPUs, 8GB RAM, and a 20GB disk
- Network connectivity between hosts with sufficient bandwidth (e.g., 10 Gbps)

**Steps:**
1. Initiate a parallel migration from Host A (QEMU 8.0.0) to Host B (QEMU 8.1.0) using --parallel-connections=3
2. Monitor migration progress via 'virsh domjobinfo' on the target host
3. Wait for migration to complete
4. Verify VM state on Host B after migration

**Expected Results:**
- Migration completes successfully without errors
- VM is running on Host B with all data intact
- No compatibility warnings or failures in QEMU logs
- Performance is comparable to same-version parallel migration

**Cleanup:**
- Destroy the VM on Host B
- Clean up any temporary migration files

**Automation Notes:** Use two VMs with different QEMU versions. Automate version detection and migration initiation via libvirt Python API.

---

## TC-PA-031: Parallel migration between x86_64 and aarch64 hosts (cross-architecture)

- **Category:** Compat
- **Priority:** P2
- **Description:** Verify that parallel migration fails gracefully with a clear error when attempted between hosts of different CPU architectures (x86_64 -> aarch64). This tests the compatibility boundary of the feature.

**Preconditions:**
- Host A: x86_64 architecture with QEMU/KVM
- Host B: aarch64 architecture with QEMU/KVM
- Both hosts have libvirt and network connectivity
- A running VM on Host A with default x86_64 CPU model

**Steps:**
1. Attempt to migrate the VM from Host A (x86_64) to Host B (aarch64) using --parallel-connections=2
2. Observe the migration initiation and any error messages
3. Check libvirt and QEMU logs on both hosts

**Expected Results:**
- Migration fails immediately with an error message indicating architecture mismatch
- No partial data transfer or VM corruption occurs
- VM remains running on Host A

**Cleanup:**
- Ensure VM is still running on Host A
- No cleanup needed on Host B

**Automation Notes:** Use two distinct hardware platforms or emulated environments. Verify error code and message parsing.

---

## TC-PA-032: Parallel migration with mixed QEMU versions (major version upgrade: 7.2 -> 8.0)

- **Category:** Compat
- **Priority:** P1
- **Description:** Verify that parallel migration works (or fails gracefully) when migrating from QEMU 7.2 to QEMU 8.0, testing major version compatibility. This is critical for upgrade scenarios.

**Preconditions:**
- Host A with QEMU 7.2.0, Host B with QEMU 8.0.0
- Both hosts have libvirt and shared storage
- A running VM on Host A with 2 vCPUs, 4GB RAM
- Network connectivity between hosts

**Steps:**
1. Initiate parallel migration from Host A (7.2) to Host B (8.0) with --parallel-connections=2
2. Monitor migration progress
3. If migration completes, verify VM functionality on Host B
4. If migration fails, capture the error message

**Expected Results:**
- Migration either completes successfully or fails with a clear compatibility error
- If successful, VM runs correctly on Host B with all features intact
- If failed, VM remains running on Host A with no data loss

**Cleanup:**
- If migration succeeded, destroy VM on Host B
- If migration failed, ensure VM is still running on Host A

**Automation Notes:** Test both success and failure scenarios. Document the exact QEMU versions used. Consider testing both directions (7.2->8.0 and 8.0->7.2).

---

## TC-PA-033: Parallel migration between different Linux distributions (e.g., RHEL 9 -> Ubuntu 22.04)

- **Category:** Compat
- **Priority:** P2
- **Description:** Verify that parallel migration works across different host OS distributions, ensuring that the feature is not tied to a specific distribution's QEMU packaging.

**Preconditions:**
- Host A: RHEL 9 with QEMU 8.0.0 (from distribution packages)
- Host B: Ubuntu 22.04 with QEMU 8.0.0 (from distribution packages)
- Both hosts have libvirt and shared storage
- A running VM on Host A with 2 vCPUs, 4GB RAM

**Steps:**
1. Initiate parallel migration from Host A (RHEL) to Host B (Ubuntu) with --parallel-connections=3
2. Monitor migration progress
3. Wait for migration to complete
4. Verify VM state and performance on Host B

**Expected Results:**
- Migration completes successfully
- VM is fully functional on Host B
- No distribution-specific errors in logs

**Cleanup:**
- Destroy VM on Host B
- Clean up any temporary files

**Automation Notes:** Use two VMs with different Linux distributions. Ensure QEMU versions are identical to isolate OS differences.

---

## TC-PA-034: Parallel migration with mixed CPU models (host-passthrough vs host-model)

- **Category:** Compat
- **Priority:** P2
- **Description:** Verify that parallel migration handles CPU model differences between source and target hosts, specifically when source uses host-passthrough and target uses host-model.

**Preconditions:**
- Two hosts with different CPU generations (e.g., Intel Skylake vs Cascade Lake)
- Both hosts have QEMU 8.0.0 and libvirt
- A running VM on Host A with CPU mode 'host-passthrough'
- Shared storage between hosts

**Steps:**
1. Configure target host B to use CPU mode 'host-model'
2. Initiate parallel migration from Host A to Host B with --parallel-connections=2
3. Monitor migration progress
4. Check if migration succeeds or fails with CPU compatibility error

**Expected Results:**
- Migration either succeeds with CPU feature negotiation or fails with a clear error about CPU incompatibility
- If successful, VM runs on Host B with appropriate CPU features
- If failed, VM remains on Host A

**Cleanup:**
- If migration succeeded, destroy VM on Host B
- If failed, ensure VM is still running on Host A

**Automation Notes:** Use two physical hosts or VMs with different CPU flags. Test both success and failure paths.

---

## TC-PA-035: Parallel migration with different libvirt versions (7.10 -> 9.0)

- **Category:** Compat
- **Priority:** P1
- **Description:** Verify that parallel migration works correctly when libvirt versions differ between source and target, as libvirt handles the migration protocol and QEMU capabilities.

**Preconditions:**
- Host A: libvirt 7.10.0 with QEMU 8.0.0
- Host B: libvirt 9.0.0 with QEMU 8.0.0
- Both hosts have shared storage and network connectivity
- A running VM on Host A with 4 vCPUs, 8GB RAM

**Steps:**
1. Initiate parallel migration from Host A (libvirt 7.10) to Host B (libvirt 9.0) with --parallel-connections=3
2. Monitor migration via 'virsh domjobinfo' on both hosts
3. Wait for migration to complete
4. Verify VM state and network connectivity on Host B

**Expected Results:**
- Migration completes successfully
- VM is running on Host B with all devices and network working
- No libvirt version mismatch errors in logs

**Cleanup:**
- Destroy VM on Host B
- Clean up any migration-related temporary files

**Automation Notes:** Use two VMs with different libvirt versions. Test both directions (older->newer and newer->older) if possible.

---

## TC-PA-036: Parallel migration with bandwidth limit and auto-converge

- **Category:** Integration
- **Priority:** P1
- **Description:** Verify that parallel migration works correctly when both bandwidth limit and auto-converge are enabled simultaneously.

**Preconditions:**
- Two hosts with QEMU/KVM and libvirt installed
- Source VM running with 4GB RAM and moderate workload
- Shared storage or NFS configured
- Network connectivity between hosts

**Steps:**
1. Set bandwidth limit to 50 MB/s on the source host
2. Enable auto-converge on the source host
3. Initiate parallel migration with --parallel-connections=3
4. Monitor migration progress and convergence
5. Verify VM continues running during migration

**Expected Results:**
- Migration completes successfully
- Bandwidth does not exceed 50 MB/s during migration
- Auto-converge throttles vCPUs if convergence stalls
- VM remains responsive throughout migration
- No data corruption after migration

**Cleanup:**
- Remove bandwidth limit configuration
- Disable auto-converge
- Clean up any temporary migration files

**Automation Notes:** Use virsh migrate with --bandwidth, --auto-converge, and --parallel flags. Monitor bandwidth with iftop or libvirt stats.

---

## TC-PA-037: Parallel migration with TLS encryption and bandwidth limit

- **Category:** Integration
- **Priority:** P1
- **Description:** Validate that parallel migration with TLS encryption respects bandwidth limits and maintains security.

**Preconditions:**
- Two hosts with TLS certificates configured for libvirt
- Source VM with 2GB RAM
- TLS-enabled migration setup (tls_port, ca-cert, etc.)
- Bandwidth limit set to 100 MB/s

**Steps:**
1. Configure TLS migration on both hosts
2. Set bandwidth limit to 100 MB/s
3. Start parallel migration with --parallel-connections=2 and --tls
4. Capture network traffic to verify encryption
5. Monitor bandwidth usage during migration

**Expected Results:**
- Migration completes successfully over TLS
- All migration traffic is encrypted (TLS 1.2 or higher)
- Bandwidth does not exceed 100 MB/s
- No TLS handshake errors or certificate issues
- VM state is consistent after migration

**Cleanup:**
- Disable TLS migration settings
- Remove bandwidth limit
- Revoke temporary certificates if used

**Automation Notes:** Use virsh migrate with --tls, --bandwidth, and --parallel flags. Verify encryption with tcpdump or Wireshark.

---

## TC-PA-038: Parallel migration with RDMA and auto-converge

- **Category:** Integration
- **Priority:** P2
- **Description:** Test parallel migration over RDMA transport with auto-converge enabled for high-performance networks.

**Preconditions:**
- Two hosts with RDMA-capable NICs (InfiniBand or RoCE)
- RDMA transport configured in libvirt
- Source VM with 8GB RAM running memory-intensive workload
- Auto-converge enabled

**Steps:**
1. Verify RDMA transport is available on both hosts
2. Enable auto-converge on source host
3. Initiate parallel migration with --parallel-connections=4 and --rdma
4. Monitor RDMA traffic using ibstat or perftest
5. Check convergence behavior under memory pressure

**Expected Results:**
- Migration completes using RDMA transport
- Auto-converge activates if memory dirtying rate is high
- RDMA bandwidth utilization is optimal
- No fallback to TCP during migration
- VM is consistent after migration

**Cleanup:**
- Disable auto-converge
- Reset RDMA configuration if modified
- Clear any RDMA connection state

**Automation Notes:** Requires RDMA hardware. Use virsh migrate with --rdma, --auto-converge, and --parallel. Monitor with ib_write_bw for bandwidth.

---

## TC-PA-039: Parallel migration with bandwidth limit and TLS encryption

- **Category:** Integration
- **Priority:** P1
- **Description:** Ensure parallel migration with both bandwidth limiting and TLS encryption works without performance degradation.

**Preconditions:**
- Two hosts with TLS configured
- Source VM with 4GB RAM
- Bandwidth limit set to 200 MB/s
- Network with at least 1 Gbps capacity

**Steps:**
1. Configure TLS certificates on both hosts
2. Set bandwidth limit to 200 MB/s
3. Start parallel migration with --parallel-connections=3 and --tls
4. Measure migration time and throughput
5. Verify TLS handshake occurs for each parallel connection

**Expected Results:**
- Migration completes with TLS encryption
- Aggregate bandwidth stays at or below 200 MB/s
- Each parallel connection uses TLS
- Migration time is reasonable (not significantly slower than non-TLS)
- No TLS errors in libvirt logs

**Cleanup:**
- Remove bandwidth limit
- Disable TLS migration settings
- Clean up certificate files if temporary

**Automation Notes:** Compare migration time with and without TLS to measure overhead. Use openssl s_client to verify TLS connections.

---

## TC-PA-040: Parallel migration with RDMA and bandwidth limit

- **Category:** Integration
- **Priority:** P2
- **Description:** Verify that bandwidth limiting works correctly with RDMA transport during parallel migration.

**Preconditions:**
- Two hosts with RDMA hardware and drivers
- RDMA transport enabled in libvirt
- Source VM with 6GB RAM
- Bandwidth limit set to 1 GB/s

**Steps:**
1. Confirm RDMA link is active (ibstatus)
2. Set bandwidth limit to 1 GB/s on source host
3. Initiate parallel migration with --parallel-connections=2 and --rdma
4. Monitor RDMA bandwidth using ib_read_bw
5. Check if bandwidth limit is enforced on RDMA traffic

**Expected Results:**
- Migration uses RDMA transport
- RDMA bandwidth does not exceed 1 GB/s
- No fallback to TCP
- Migration completes successfully
- VM is operational on destination host

**Cleanup:**
- Remove bandwidth limit
- Reset RDMA configuration
- Verify RDMA link state is normal

**Automation Notes:** RDMA bandwidth limiting may require kernel or firmware support. Use perf query to monitor actual throughput.

---

## TC-PA-041: Parallel migration with TLS, auto-converge, and bandwidth limit

- **Category:** Integration
- **Priority:** P1
- **Description:** Comprehensive test combining TLS encryption, auto-converge, and bandwidth limiting in a single parallel migration.

**Preconditions:**
- Two hosts with TLS configured
- Auto-converge enabled on source
- Bandwidth limit set to 150 MB/s
- Source VM with 8GB RAM running stress workload

**Steps:**
1. Configure all three features: TLS, auto-converge, bandwidth limit
2. Start parallel migration with --parallel-connections=4
3. Monitor TLS connections, bandwidth usage, and CPU throttling
4. Introduce memory pressure to trigger auto-converge
5. Verify all features work simultaneously

**Expected Results:**
- Migration completes with all features active
- TLS encryption is applied to all parallel connections
- Bandwidth stays within 150 MB/s limit
- Auto-converge throttles vCPUs when needed
- No feature conflicts or errors in logs
- VM is consistent and responsive after migration

**Cleanup:**
- Disable auto-converge
- Remove bandwidth limit
- Disable TLS migration settings
- Clean up any temporary configurations

**Automation Notes:** This is a stress test. Use multiple monitoring tools: tcpdump for TLS, libvirt stats for bandwidth, and top for CPU throttling.

---
