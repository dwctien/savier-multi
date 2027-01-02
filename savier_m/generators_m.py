"""Generator cho SAVIER-M: như `savier/generators.py` (không đổi), thêm ảnh tham chiếu đã xử lý sẵn và nhiều hơn hai ảnh cho SDXL.

Với một hoặc hai ảnh, `SDXLGenM` gọi đúng đường của `SDXLGen`. Nhiều ảnh trong một IP-Adapter: token các ảnh nối lại trong cùng một
softmax, nên `ip_scale` giữ nguyên, không chia theo số ảnh.
CLIPImageProcessor cắt giữa ảnh thành hình vuông; ảnh đưa vào với `square=True` phải vuông sẵn để không mất hai bên.
"""
from __future__ import annotations

from savier.generators import FluxGen, SDXLGen


def require_square(refs: list[str]) -> None:
    from PIL import Image
    for p in refs:
        with Image.open(p) as im:
            if im.width != im.height:
                raise ValueError(f"{p}: {im.width}x{im.height}, expected a square image (CLIP would crop the sides)")


class SDXLGenM(SDXLGen):
    def _ip_embeds(self, refs: list[str]):
        if len(refs) <= 2:
            return super()._ip_embeds(refs)
        from PIL import Image                       # như SDXLGen._ip_embeds, không cắt danh sách còn hai ảnh
        imgs = [Image.open(p).convert("RGB") for p in refs]
        enc = self.pipe.image_encoder; up = next(self.pipe.unet.parameters()); enc.to(up.device, dtype=up.dtype)
        emb = self.pipe.prepare_ip_adapter_image_embeds(ip_adapter_image=[imgs], ip_adapter_image_embeds=None, device=self.pipe._execution_device,
                                                        num_images_per_prompt=1, do_classifier_free_guidance=self.guidance > 1.0)
        enc.to("cpu")
        return emb

    def generate(self, prompt, seed, out_path, refs=None, square=False):
        if square: require_square(refs or [])
        if refs: self.log(f"  [SDXLGenM] {len(refs)} reference image(s)")
        return super().generate(prompt, seed, out_path, refs=refs)


class FluxGenM(FluxGen):
    """FLUX nhận một ảnh: XLabs IP-Adapter ở đây chỉ chạy với một ảnh và protocol không có biến thể FLUX nhiều ảnh."""

    def generate(self, prompt, seed, out_path, refs=None, square=False):
        if refs and len(refs) > 1:
            raise ValueError(f"FLUX takes one reference image, got {len(refs)}")
        if square: require_square(refs or [])
        return super().generate(prompt, seed, out_path, refs=refs)
