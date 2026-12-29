"""Danh sách linh vật. Muốn thêm con mới: tạo một file giống dog.py rồi thêm vào SPECIES."""
from . import cat, dog, horse, snake

SPECIES = {"dog": dog, "cat": cat, "horse": horse, "snake": snake}
