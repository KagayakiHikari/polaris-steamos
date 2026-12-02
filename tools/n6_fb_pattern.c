/* RAM-only display scanout check through the Linux framebuffer API.
 * Writes eight vertical color bars, never accesses a storage block device.
 */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <linux/fb.h>

static uint32_t channel(unsigned value, struct fb_bitfield f) {
    if (!f.length) return 0;
    return ((value * ((1u << f.length) - 1u) / 255u) << f.offset);
}
int main(int argc, char **argv) {
    struct fb_fix_screeninfo f = {0};
    struct fb_var_screeninfo v = {0};
    int fd = open("/dev/fb0", O_RDWR | O_CLOEXEC);
    if (fd < 0) { perror("open fb0"); return 1; }
    if (ioctl(fd, FBIOGET_FSCREENINFO, &f) || ioctl(fd, FBIOGET_VSCREENINFO, &v)) {
        perror("fb info"); close(fd); return 1;
    }
    printf("FB id=%.16s visible=%ux%u virtual=%ux%u bpp=%u stride=%u size=%u offset=%u,%u\n",
           f.id,v.xres,v.yres,v.xres_virtual,v.yres_virtual,v.bits_per_pixel,f.line_length,f.smem_len,v.xoffset,v.yoffset);
    if (argc != 2 || strcmp(argv[1], "--bars")) { close(fd); return 0; }
    if (strncmp(f.id,"msmdrmfb",8) || v.bits_per_pixel != 32 || !v.xres || !v.yres ||
        !f.smem_len || f.smem_len > 64u*1024u*1024u || f.type != FB_TYPE_PACKED_PIXELS ||
        v.red.length > 8 || v.green.length > 8 || v.blue.length > 8 || v.transp.length > 8 ||
        v.red.offset+v.red.length > 32 || v.green.offset+v.green.length > 32 ||
        v.blue.offset+v.blue.length > 32 || v.transp.offset+v.transp.length > 32 ||
        (uint64_t)(v.xoffset+v.xres)*4 > f.line_length ||
        (uint64_t)(v.yoffset+v.yres)*f.line_length > f.smem_len) {
        fprintf(stderr,"Unsupported framebuffer layout; no write\n"); close(fd); return 2;
    }
    uint8_t *map = mmap(NULL,f.smem_len,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
    if (map == MAP_FAILED) { perror("mmap fb"); close(fd); return 1; }
    const unsigned colors[8][3]={{255,255,255},{255,255,0},{0,255,255},{0,255,0},{255,0,255},{255,0,0},{0,0,255},{0,0,0}};
    for(unsigned y=0;y<v.yres;y++) {
        uint32_t *row=(uint32_t *)(map+(y+v.yoffset)*f.line_length)+v.xoffset;
        for(unsigned x=0;x<v.xres;x++) {
            const unsigned *c=colors[(uint64_t)x*8/v.xres];
            row[x]=channel(c[0],v.red)|channel(c[1],v.green)|channel(c[2],v.blue)|channel(255,v.transp);
        }
    }
    __sync_synchronize();
    puts("FB_BARS_WRITTEN; visual confirmation required; this is CPU fill, not GPU rendering");
    munmap(map,f.smem_len); close(fd); return 0;
}
