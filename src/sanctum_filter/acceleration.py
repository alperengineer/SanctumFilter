"""İsteğe bağlı OpenCL GPU filtreleri; kaynaklar işleme thread'inde sahiplenilir."""

import logging
from collections import OrderedDict

import cv2
import numpy as np

MODES = {
    "original": 0,
    "grayscale": 1,
    "negative": 2,
    "purple": 3,
    "thermal": 4,
    "rainbow": 5,
    "sepia": 6,
    "blur": 9,
}

KERNEL_SOURCE = r"""
int reflect101(int x, int n) {
    if (n == 1) return 0;
    while (x < 0 || x >= n) x = x < 0 ? -x : 2*n-x-2;
    return x;
}
__kernel void horizontal(__global const uchar *src, __global float *tmp,
                         __global const float *weights, int radius, int w, int h, int c) {
    int i=get_global_id(0); if(i>=w*h*c) return;
    int channel=i%c, x=(i/c)%w, y=i/(w*c);
    float value=0;
    for(int k=-radius;k<=radius;k++)
        value+=weights[k+radius]*src[(y*w+reflect101(x+k,w))*c+channel];
    tmp[i]=value;
}
__kernel void vertical(__global const float *tmp, __global uchar *out,
                       __global const float *weights, int radius, int w, int h, int c) {
    int i=get_global_id(0); if(i>=w*h*c) return;
    int channel=i%c, x=(i/c)%w, y=i/(w*c);
    float value=0;
    for(int k=-radius;k<=radius;k++)
        value+=weights[k+radius]*tmp[(reflect101(y+k,h)*w+x)*c+channel];
    out[i]=convert_uchar_sat_rte(value);
}
__kernel void filter_compose(__global const uchar *src, __global const uchar *mask,
                             __global uchar *out, __global const uchar *lut,
                             __global const uchar *blurred, int mode, int pixels) {
    int p=get_global_id(0); if(p>=pixels) return;
    int i=p*3;
    if(!mask[p] || mode==0) {out[i]=src[i];out[i+1]=src[i+1];out[i+2]=src[i+2];return;}
    float b=src[i],g=src[i+1],r=src[i+2];
    int gray=((int)b*1868+(int)g*9617+(int)r*4899+8192)>>14;
    if(mode==1) {out[i]=gray;out[i+1]=gray;out[i+2]=gray;}
    if(mode==2) {out[i]=255-src[i];out[i+1]=255-src[i+1];out[i+2]=255-src[i+2];}
    if(mode==3) {
        out[i]=convert_uchar_sat_rtz(.25f*b+.75f*(gray*.95f+30));
        out[i+1]=convert_uchar_sat_rtz(.25f*g+.75f*gray*.40f);
        out[i+2]=convert_uchar_sat_rtz(.25f*r+.75f*(gray*.8f+20));
    }
    if(mode==4 || mode==5) {
        int j=((mode==5?256:0)+gray)*3;
        out[i]=lut[j];out[i+1]=lut[j+1];out[i+2]=lut[j+2];
    }
    if(mode==6) {
        out[i]=convert_uchar_sat_rtz(.131f*b+.534f*g+.272f*r);
        out[i+1]=convert_uchar_sat_rtz(.168f*b+.686f*g+.349f*r);
        out[i+2]=convert_uchar_sat_rtz(.189f*b+.769f*g+.393f*r);
    }
    if(mode==9) {out[i]=blurred[i];out[i+1]=blurred[i+1];out[i+2]=blurred[i+2];}
}
"""


class OpenCLProcessor:
    def __init__(self):
        import pyopencl as cl

        self.cl = cl
        devices = [d for p in cl.get_platforms() for d in p.get_devices(device_type=cl.device_type.GPU)]
        if not devices:
            raise RuntimeError("OpenCL GPU aygıtı bulunamadı")
        device = next((d for d in devices if "nvidia" in d.vendor.lower()), devices[0])
        self.name = device.name.strip()
        self.context = cl.Context([device])
        self.queue = cl.CommandQueue(self.context)
        self.program = cl.Program(self.context, KERNEL_SOURCE).build(cache_dir=False)
        self.horizontal = cl.Kernel(self.program, "horizontal")
        self.vertical = cl.Kernel(self.program, "vertical")
        self.filter_kernel = cl.Kernel(self.program, "filter_compose")
        ramp = np.arange(256, dtype=np.uint8).reshape(-1, 1)
        lut = np.concatenate(
            [cv2.applyColorMap(ramp, cv2.COLORMAP_INFERNO), cv2.applyColorMap(ramp, cv2.COLORMAP_TURBO)]
        ).ravel()
        self.lut = cl.Buffer(self.context, cl.mem_flags.READ_ONLY | cl.mem_flags.COPY_HOST_PTR, hostbuf=lut)
        self.buffers = OrderedDict()
        self.weights = None
        self.weight_sigma = None

    def _buffers(self, shape):
        key = tuple(shape)
        if key not in self.buffers:
            size = int(np.prod(shape))
            flags = self.cl.mem_flags.READ_WRITE
            self.buffers[key] = [
                self.cl.Buffer(self.context, flags, n)
                for n in (size, size * 4, size, size, shape[0] * shape[1])
            ]
            if len(self.buffers) > 3:
                self.buffers.popitem(last=False)
        self.buffers.move_to_end(key)
        return self.buffers[key]

    def _blur(self, buffers, shape, sigma):
        if self.weight_sigma != sigma:
            radius = int(np.ceil(3 * sigma))
            k = np.arange(-radius, radius + 1, dtype=np.float32)
            weights = np.exp(-0.5 * (k / sigma) ** 2)
            weights /= weights.sum()
            self.weights = self.cl.Buffer(
                self.context, self.cl.mem_flags.READ_ONLY | self.cl.mem_flags.COPY_HOST_PTR, hostbuf=weights
            )
            self.weight_sigma, self.radius = sigma, radius
        h, w = shape[:2]
        c = shape[2] if len(shape) == 3 else 1
        args = [np.int32(n) for n in (self.radius, w, h, c)]
        self.horizontal(self.queue, (w * h * c,), None, buffers[0], buffers[1], self.weights, *args)
        self.vertical(self.queue, (w * h * c,), None, buffers[1], buffers[2], self.weights, *args)

    def gaussian(self, frame, sigma):
        frame = np.ascontiguousarray(frame)
        buffers = self._buffers(frame.shape)
        self.cl.enqueue_copy(self.queue, buffers[0], frame, is_blocking=False)
        self._blur(buffers, frame.shape, sigma)
        output = np.empty_like(frame)
        self.cl.enqueue_copy(self.queue, output, buffers[2], is_blocking=True)
        return output

    def compose(self, frame, mask, name):
        frame, mask = np.ascontiguousarray(frame), np.ascontiguousarray(mask)
        buffers = self._buffers(frame.shape)
        self.cl.enqueue_copy(self.queue, buffers[0], frame, is_blocking=False)
        self.cl.enqueue_copy(self.queue, buffers[4], mask, is_blocking=False)
        if name == "blur":
            self._blur(buffers, frame.shape, max(1.0, frame.shape[0] / 80))
        self.filter_kernel(
            self.queue,
            (frame.shape[0] * frame.shape[1],),
            None,
            buffers[0],
            buffers[4],
            buffers[3],
            self.lut,
            buffers[2],
            np.int32(MODES[name]),
            np.int32(frame.shape[0] * frame.shape[1]),
        )
        output = np.empty_like(frame)
        self.cl.enqueue_copy(self.queue, output, buffers[3], is_blocking=True)
        return output

    def close(self):
        self.queue.finish()
        self.buffers.clear()
        self.weights = None


def create_accelerator(mode):
    if mode == "cpu":
        return None, "CPU"
    try:
        gpu = OpenCLProcessor()
        return gpu, f"GPU OpenCL — {gpu.name}"
    except Exception as exc:
        if mode == "opencl":
            raise RuntimeError(f"GPU açılamadı: {exc}. CPU için --processing-backend cpu kullanın.") from exc
        logging.getLogger(__name__).warning("GPU kullanılamadı; CPU seçildi: %s", exc)
        return None, f"CPU (GPU kullanılamadı: {exc})"
