
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer


BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = BASE_DIR / "models" / "e5-onnx"


class ONNXQueryEncoder:
    def __init__(self):
        self.tokenizer = Tokenizer.from_file(
            str(MODEL_DIR / "tokenizer.json")
        )

        self.tokenizer.enable_truncation(max_length=512)

        self.session = ort.InferenceSession(
            str(MODEL_DIR / "model.onnx"),
            providers=["CPUExecutionProvider"]
        )

    def __call__(self, query: str) -> np.ndarray:
        # Prefix wajib untuk query pada model E5
        text = "query: " + query.strip()

        encoded = self.tokenizer.encode(text)

        input_ids = np.array(
            [encoded.ids], dtype=np.int64
        )
        attention_mask = np.array(
            [encoded.attention_mask], dtype=np.int64
        )
        token_type_ids = np.array(
            [encoded.type_ids], dtype=np.int64
        )

        outputs = self.session.run(
            ["last_hidden_state"],
            {
                "input_ids": input_ids,
                "attention_mask": attention_mask,
                "token_type_ids": token_type_ids,
            }
        )

        # Mean pooling menggunakan attention mask
        token_embeddings = outputs[0]
        mask = attention_mask[:, :, np.newaxis].astype(np.float32)

        summed = np.sum(token_embeddings * mask, axis=1)
        counts = np.clip(np.sum(mask, axis=1), 1e-9, None)

        embedding = summed / counts

        return embedding[0].astype(np.float32)
