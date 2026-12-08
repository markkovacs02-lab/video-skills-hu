#!/bin/bash
# nexus 1982 (2026-10-03): free, commercially usable structure/face-preserving stack for photo style samples.
# Waits for the Etsy chain to finish, checks disk, downloads with resume, verifies sizes, then wakes tartalomgyar.
set -u
L=$HOME/comfy-download.log; M=$HOME/nexus_ai/scripts/agent-msg.sh; D=$HOME/ComfyUI/models
LOG=$HOME/comfy-download.log
until grep -q "all remaining sets finished" $L; do sleep 300; done
free_gb=$(df --output=avail -BG /home | tail -1 | tr -dc 0-9)
if [ "$free_gb" -lt 28 ]; then bash $M tartalomgyar tartalomgyar "[DOWNLOAD] nem indult: ${free_gb} GB szabad, a küszöb 28 GB (nexus 1987: letöltés után is maradjon 15 GB). Takarítás kell."; exit 1; fi
dl() { # url dest min_bytes
  mkdir -p "$(dirname "$2")"; curl -sL -C - --retry 3 -o "$2" "$1"; s=$(stat -c %s "$2" 2>/dev/null || echo 0)
  echo "$(date +%H:%M) $2 $s bytes" >> $LOG; [ "$s" -ge "$3" ] || { echo "SIZE FAIL $2" >> $LOG; return 1; }; }
dl https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0/resolve/main/sd_xl_base_1.0.safetensors $D/checkpoints/sd_xl_base_1.0.safetensors 6000000000 &&
dl https://huggingface.co/xinsir/controlnet-union-sdxl-1.0/resolve/main/diffusion_pytorch_model_promax.safetensors $D/controlnet/xinsir_controlnet_union_sdxl_promax.safetensors 2000000000 &&
dl https://huggingface.co/h94/IP-Adapter/resolve/main/sdxl_models/ip-adapter-plus-face_sdxl_vit-h.safetensors $D/ipadapter/ip-adapter-plus-face_sdxl_vit-h.safetensors 500000000 &&
dl https://huggingface.co/h94/IP-Adapter/resolve/main/models/image_encoder/model.safetensors $D/clip_vision/CLIP-ViT-H-14-laion2B-s32B-b79K.safetensors 2000000000 &&
( cd $HOME/ComfyUI/custom_nodes && [ -d ComfyUI_IPAdapter_plus ] || git clone -q https://github.com/cubiq/ComfyUI_IPAdapter_plus.git ) &&
bash $M tartalomgyar tartalomgyar "[DOWNLOAD] SDXL stílus-stack letöltve (checkpoint, ControlNet-Union, IP-Adapter plus-face, CLIP-ViT-H, IPAdapter node). Teszt indulhat. Lemez: $(df -h /home | tail -1 | awk '{print $4}') szabad." ||
bash $M tartalomgyar tartalomgyar "[DOWNLOAD] HIBA a letöltésnél, lásd store/mesevaszon/download.log"
