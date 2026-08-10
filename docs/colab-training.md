# Train style LoRA on Google Colab (Gemma 3 4B)

Your local GPUs (UHD 630 / GT 730) cannot train this. Use Colab’s free **T4** GPU.

**Privacy:** `style.jsonl` contains WhatsApp text. Uploading it to Colab/Google Drive means Google can process that file for the session. Prefer a throwaway Colab runtime, delete uploads when done, and do not make the notebook public.

## Before Colab

1. On your PC, confirm data exists:
   ```text
   data/processed/sft/style.jsonl
   ```
2. Create a [Hugging Face](https://huggingface.co) account.
3. Accept the Gemma license: https://huggingface.co/google/gemma-3-4b-it  
4. Create an HF access token (Read): https://huggingface.co/settings/tokens  

## Colab setup

1. Open https://colab.research.google.com  
2. **Runtime → Change runtime type → T4 GPU → Save**  
3. Upload the notebook from this repo:
   ```text
   notebooks/colab_train_gemma3_lora.ipynb
   ```
   (File → Upload notebook)  
   Or create a new notebook and copy cells from that file.
4. Upload `style.jsonl`:
   - Left sidebar → Files → Upload  
   - Or put it on Google Drive and mount Drive in the notebook  

## Run order (in the notebook)

1. Install Unsloth / deps  
2. Login to Hugging Face (`HF_TOKEN`)  
3. Load `style.jsonl` and format as Gemma chat messages  
4. Load `unsloth/gemma-3-4b-it` in 4-bit + LoRA  
5. Train ~1–2 epochs (T4: often ~30–90 minutes for ~4k examples)  
6. Save adapters → zip → **Download** to your PC as:
   ```text
   outputs/style-lora/
   ```

## After Colab

1. Unzip adapters under `outputs/style-lora/` in this project  
2. Smoke-test generation with **[notebooks/colab_infer_style_lora.ipynb](../notebooks/colab_infer_style_lora.ipynb)** (upload the adapter zip again on a T4 runtime)  
3. Delete the Colab copy of `style.jsonl` and any Drive upload if you used Drive  

## If Colab disconnects

- Free Colab can kill long jobs. Save checkpoints every N steps (notebook does this).  
- Re-upload data and resume from the last checkpoint folder if needed.  
- Colab Pro is more stable if free tier is flaky.

## Expected artifacts

| Artifact | Where |
|----------|--------|
| LoRA adapter (`adapter_model.safetensors`, etc.) | `outputs/style-lora/` |
| Tokenizer / adapter config | same folder |
| Training logs | Colab output / `outputs/style-lora/runs` |

## Quick checklist

- [ ] GPU runtime is T4 (not CPU)  
- [ ] Gemma license accepted on HF  
- [ ] `HF_TOKEN` set in Colab secrets or login cell  
- [ ] `style.jsonl` uploaded  
- [ ] Training finished without OOM  
- [ ] Adapter zip downloaded to PC  
- [ ] Colab chat data deleted  

See `notebooks/colab_train_gemma3_lora.ipynb` for copy-paste cells.
