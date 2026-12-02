/* SPDX-License-Identifier: MIT */
/*
 * Bounded, host-only MSM DRM probe for the Polaris GPU.
 *
 * This checks read-only MSM parameters, then submits one CP_NOP Type-7 packet
 * from a fresh 4 KiB GEM buffer and waits at most three seconds on the
 * returned sync_file fence. It does not draw, write a GPU buffer, touch
 * registers directly, or require elevated privileges.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

#include <linux/sync_file.h>
#include <drm.h>
#include <msm_drm.h>

#define NODE_DEFAULT "/dev/dri/renderD128"
#define BO_SIZE 4096
#define FENCE_TIMEOUT_MS 3000
#define CPU_PREP_TIMEOUT_NS 1000000000LL

static unsigned int pm4_parity(uint32_t value)
{
	uint32_t folded = value ^ (value >> 4) ^ (value >> 8) ^
			   (value >> 12) ^ (value >> 16) ^ (value >> 20) ^
			   (value >> 24) ^ (value >> 28);

	return (0x9669U >> (folded & 0xfU)) & 1U;
}

/* Mirrors the local MSM driver's PKT7(CP_NOP, 0) encoding. */
static uint32_t cp_nop_header(void)
{
	const uint32_t cp_type7_pkt = 0x70000000U;
	const uint32_t cp_nop = 0x10U;
	const uint32_t count = 0;

	return cp_type7_pkt | count | (pm4_parity(count) << 15) |
	       ((cp_nop & 0x7fU) << 16) | (pm4_parity(cp_nop) << 23);
}

static int get_param(int fd, uint32_t param, uint64_t *value)
{
	struct drm_msm_param p = {
		.pipe = MSM_PIPE_3D0,
		.param = param,
	};

	if (ioctl(fd, DRM_IOCTL_MSM_GET_PARAM, &p) < 0)
		return -1;

	*value = p.value;
	return 0;
}

static int set_cpu_prep_timeout(struct drm_msm_timespec *timeout)
{
	struct timespec now;

	if (clock_gettime(CLOCK_MONOTONIC, &now) < 0)
		return -1;

	timeout->tv_sec = now.tv_sec + CPU_PREP_TIMEOUT_NS / 1000000000LL;
	timeout->tv_nsec = now.tv_nsec + CPU_PREP_TIMEOUT_NS % 1000000000LL;
	if (timeout->tv_nsec >= 1000000000LL) {
		timeout->tv_sec++;
		timeout->tv_nsec -= 1000000000LL;
	}

	return 0;
}

int main(int argc, char **argv)
{
	const char *node = argc > 1 ? argv[1] : NODE_DEFAULT;
	struct drm_msm_gem_new gem = { .size = BO_SIZE, .flags = MSM_BO_WC };
	struct drm_msm_gem_info info = { 0 };
	struct drm_msm_gem_cpu_prep prep = { 0 };
	struct drm_msm_gem_cpu_fini fini = { 0 };
	struct drm_msm_gem_submit_bo submit_bo = { 0 };
	struct drm_msm_gem_submit_cmd submit_cmd = { 0 };
	struct drm_msm_gem_submit submit = { 0 };
	struct sync_file_info fence_info = { 0 };
	struct pollfd fence_poll = { .fd = -1, .events = POLLIN };
	uint64_t gpu_id, chip_id, gmem_size;
	uint32_t *cmd_map = MAP_FAILED;
	int fd = -1, fence_fd = -1, ret = EXIT_FAILURE;

	if (argc > 2) {
		fprintf(stderr, "usage: %s [render-node]\n", argv[0]);
		return 2;
	}

	fd = open(node, O_RDWR | O_CLOEXEC);
	if (fd < 0) {
		fprintf(stderr, "open %s: %s\n", node, strerror(errno));
		goto out;
	}
	printf("device=%s\n", node);

	if (get_param(fd, MSM_PARAM_GPU_ID, &gpu_id) < 0 ||
	    get_param(fd, MSM_PARAM_CHIP_ID, &chip_id) < 0 ||
	    get_param(fd, MSM_PARAM_GMEM_SIZE, &gmem_size) < 0) {
		fprintf(stderr, "MSM GET_PARAM failed: %s\n", strerror(errno));
		goto out;
	}
	printf("MSM_PARAM_GPU_ID=0x%" PRIx64 "\n", gpu_id);
	printf("MSM_PARAM_CHIP_ID=0x%" PRIx64 "\n", chip_id);
	printf("MSM_PARAM_GMEM_SIZE=%" PRIu64 " bytes\n", gmem_size);

	if (ioctl(fd, DRM_IOCTL_MSM_GEM_NEW, &gem) < 0) {
		fprintf(stderr, "MSM GEM_NEW: %s\n", strerror(errno));
		goto out;
	}
	printf("GEM_NEW handle=%u size=%u flags=MSM_BO_WC\n", gem.handle,
	       BO_SIZE);

	info.handle = gem.handle;
	info.info = MSM_INFO_GET_OFFSET;
	if (ioctl(fd, DRM_IOCTL_MSM_GEM_INFO, &info) < 0) {
		fprintf(stderr, "MSM GEM_INFO(GET_OFFSET): %s\n", strerror(errno));
		goto close_bo;
	}

	cmd_map = mmap(NULL, BO_SIZE, PROT_READ | PROT_WRITE, MAP_SHARED, fd,
		       (off_t)info.value);
	if (cmd_map == MAP_FAILED) {
		fprintf(stderr, "mmap GEM: %s\n", strerror(errno));
		goto close_bo;
	}

	prep.handle = gem.handle;
	prep.op = MSM_PREP_WRITE;
	if (set_cpu_prep_timeout(&prep.timeout) < 0) {
		fprintf(stderr, "clock_gettime: %s\n", strerror(errno));
		goto unmap_bo;
	}
	if (ioctl(fd, DRM_IOCTL_MSM_GEM_CPU_PREP, &prep) < 0) {
		fprintf(stderr, "MSM GEM_CPU_PREP: %s\n", strerror(errno));
		goto unmap_bo;
	}

	cmd_map[0] = cp_nop_header();
	__sync_synchronize();

	fini.handle = gem.handle;
	if (ioctl(fd, DRM_IOCTL_MSM_GEM_CPU_FINI, &fini) < 0) {
		fprintf(stderr, "MSM GEM_CPU_FINI: %s\n", strerror(errno));
		goto unmap_bo;
	}

	submit_bo.flags = MSM_SUBMIT_BO_READ;
	submit_bo.handle = gem.handle;
	submit_cmd.type = MSM_SUBMIT_CMD_BUF;
	submit_cmd.submit_idx = 0;
	submit_cmd.size = sizeof(uint32_t);
	submit.bos = (uintptr_t)&submit_bo;
	submit.cmds = (uintptr_t)&submit_cmd;
	submit.nr_bos = 1;
	submit.nr_cmds = 1;
	submit.flags = MSM_PIPE_3D0 | MSM_SUBMIT_FENCE_FD_OUT;
	submit.fence_fd = -1;
	/* queueid 0 is the documented legacy default submit queue. */

	if (ioctl(fd, DRM_IOCTL_MSM_GEM_SUBMIT, &submit) < 0) {
		fprintf(stderr, "MSM GEM_SUBMIT(CP_NOP): %s\n", strerror(errno));
		goto unmap_bo;
	}
	fence_fd = submit.fence_fd;
	if (fence_fd < 0) {
		fprintf(stderr, "MSM GEM_SUBMIT returned no output fence\n");
		goto unmap_bo;
	}
	printf("GEM_SUBMIT accepted: CP_NOP packet, fence_fd=%d\n", fence_fd);

	fence_poll.fd = fence_fd;
	{
		int poll_ret = poll(&fence_poll, 1, FENCE_TIMEOUT_MS);

		if (poll_ret < 0) {
			fprintf(stderr, "fence poll: %s\n", strerror(errno));
			goto unmap_bo;
		}
		if (poll_ret == 0) {
			fprintf(stderr, "fence timeout after %d ms\n",
				FENCE_TIMEOUT_MS);
			goto unmap_bo;
		}
		if (fence_poll.revents & (POLLERR | POLLNVAL)) {
			fprintf(stderr, "fence poll error: revents=0x%x\n",
				fence_poll.revents);
			goto unmap_bo;
		}
	}
	if (ioctl(fence_fd, SYNC_IOC_FILE_INFO, &fence_info) < 0) {
		fprintf(stderr, "SYNC_IOC_FILE_INFO: %s\n", strerror(errno));
		goto unmap_bo;
	}
	if (fence_info.status < 0) {
		fprintf(stderr, "GPU fence completed with error status=%d\n",
			fence_info.status);
		goto unmap_bo;
	}
	if (fence_info.status != 1) {
		fprintf(stderr, "fence poll returned but status=%d\n",
			fence_info.status);
		goto unmap_bo;
	}

	printf("fence signaled successfully; submission path completed\n");
	printf("LIMIT: no draw, shader, buffer write, scanout, or acceleration test\n");
	ret = EXIT_SUCCESS;

unmap_bo:
	if (cmd_map != MAP_FAILED)
		munmap(cmd_map, BO_SIZE);
close_bo:
	if (gem.handle) {
		struct drm_gem_close close_bo = { .handle = gem.handle };

		if (ioctl(fd, DRM_IOCTL_GEM_CLOSE, &close_bo) < 0)
			fprintf(stderr, "DRM GEM_CLOSE: %s\n", strerror(errno));
	}
out:
	if (fence_fd >= 0)
		close(fence_fd);
	if (fd >= 0)
		close(fd);
	return ret;
}
