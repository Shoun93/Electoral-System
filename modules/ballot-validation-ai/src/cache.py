"""Checksum- and configuration-aware cache for per-box CNN probabilities."""
import hashlib
import json
import os
import tempfile
import zipfile
import zlib

import numpy as np

CACHE_SCHEMA_VERSION = 3
_CACHE_KEYS = ("tr", "va", "te")


def _feed(digest, data):
    """Độ dài đứng trước: hai bộ đầu vào khác nhau không cho cùng một chuỗi byte."""
    digest.update(len(data).to_bytes(8, "big"))
    digest.update(data)


def _update_array(digest, name, value):
    arr = np.asarray(value)
    _feed(digest, name.encode("utf-8"))
    _feed(digest, str(arr.dtype).encode("ascii"))
    _feed(digest, json.dumps(arr.shape).encode("ascii"))
    if arr.dtype.hasobject:
        payload = json.dumps(arr.tolist(), ensure_ascii=False, separators=(",", ":"))
        _feed(digest, payload.encode("utf-8"))
    else:
        _feed(digest, np.ascontiguousarray(arr).tobytes())


def compute_cache_key(arrays, config, model_sha256, seed=42, folds=5):
    """Hash all data, split, training configuration, model identity, and cache schema."""
    digest = hashlib.sha256()
    _feed(digest, f"mark-prob-cache-v{CACHE_SCHEMA_VERSION}".encode("ascii"))
    _feed(digest, json.dumps(config, sort_keys=True, ensure_ascii=False,
                             separators=(",", ":"), allow_nan=False).encode("utf-8"))
    _feed(digest, str(model_sha256 or "").encode("ascii"))
    _feed(digest, str(int(seed)).encode("ascii"))
    _feed(digest, str(int(folds)).encode("ascii"))
    for name in sorted(arrays):
        _update_array(digest, name, arrays[name])
    return digest.hexdigest()


def _content_sha256(values):
    digest = hashlib.sha256()
    for name in _CACHE_KEYS:
        _update_array(digest, name, values[name])
    return digest.hexdigest()


def _valid_probabilities(value, expected_rows):
    arr = np.asarray(value)
    return (arr.ndim == 2 and arr.shape[0] == expected_rows
            and arr.shape[1] > 0 and np.issubdtype(arr.dtype, np.number)
            and np.isfinite(arr).all() and (arr >= 0).all() and (arr <= 1).all())


def load_mark_prob_cache(path, expected_key, expected_rows):
    """Return cached arrays only when key, schema, content digest, shapes, and values all validate.

    Limit: whoever can write the file can also write a new digest; this finds damage, not an attacker."""
    try:
        with np.load(path, allow_pickle=False) as data:
            if int(data["schema_version"].item()) != CACHE_SCHEMA_VERSION:
                return None
            if str(data["cache_key"].item()) != expected_key:
                return None
            result = {key: np.asarray(data[key]) for key in _CACHE_KEYS}
            if str(data["content_sha256"].item()) != _content_sha256(result):
                return None
        if not all(_valid_probabilities(result[k], expected_rows[k]) for k in _CACHE_KEYS):
            return None
        return result
    except (OSError, ValueError, KeyError, EOFError, TypeError, zipfile.BadZipFile, zlib.error,
            NotImplementedError):
        return None


def save_mark_prob_cache(path, cache_key, tr, va, te):
    """Atomically replace the cache so an interrupted write cannot leave a valid-looking file."""
    values = {"tr": np.asarray(tr), "va": np.asarray(va), "te": np.asarray(te)}
    if not all(_valid_probabilities(values[k], values[k].shape[0]) for k in _CACHE_KEYS):
        raise ValueError("Cache probabilities must be finite 2-D arrays in [0, 1]")
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".mark-cache-", suffix=".npz", dir=directory)
    try:
        with os.fdopen(fd, "wb") as stream:
            np.savez_compressed(stream, schema_version=np.asarray(CACHE_SCHEMA_VERSION),
                                cache_key=np.asarray(cache_key),
                                content_sha256=np.asarray(_content_sha256(values)), **values)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
