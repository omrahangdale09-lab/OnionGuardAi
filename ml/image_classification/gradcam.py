from __future__ import annotations

import base64
import io

import numpy as np
import torch
from PIL import Image
from torch import nn

from ml.image_classification.model import last_conv_module


class GradCAM:
    def __init__(self, model: nn.Module):
        self.model = model
        self.activations = None
        self.gradients = None
        self._hooks = []
        target = last_conv_module(model)
        self._hooks.append(target.register_forward_hook(self._forward_hook))
        self._hooks.append(target.register_full_backward_hook(self._backward_hook))

    def close(self) -> None:
        for hook in self._hooks:
            hook.remove()
        self._hooks = []

    def _forward_hook(self, module, inp, out):
        self.activations = out.detach()

    def _backward_hook(self, module, grad_in, grad_out):
        self.gradients = grad_out[0].detach()

    def overlay(self, tensor_image: torch.Tensor, class_index: int, original: Image.Image) -> str:
        self.model.zero_grad()
        logits = self.model(tensor_image)
        score = logits[0, class_index]
        score.backward()
        grads = self.gradients[0]
        acts = self.activations[0]
        weights = grads.mean(dim=(1, 2))
        cam = torch.relu((weights[:, None, None] * acts).sum(0))
        cam = cam.cpu().numpy()
        cam -= cam.min()
        if cam.max() > 0:
            cam /= cam.max()
        cam_img = Image.fromarray(np.uint8(255 * cam)).resize(original.size, Image.BILINEAR)
        cam_arr = np.array(cam_img)
        heat = np.zeros((original.size[1], original.size[0], 3), dtype=np.uint8)
        heat[..., 0] = cam_arr
        heat[..., 1] = np.uint8(cam_arr * 0.3)
        base = np.array(original.convert("RGB")).astype(np.float32)
        overlay = (0.55 * base + 0.45 * heat).clip(0, 255).astype(np.uint8)
        out = Image.fromarray(overlay)
        buf = io.BytesIO()
        out.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")
