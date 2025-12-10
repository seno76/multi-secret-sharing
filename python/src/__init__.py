"""
Multi-Secret Sharing - Схема разделения мультисекретов.
Реализация на Python.
"""

from .galois_field import GaloisField
from .prime_generator import find_suitable_prime, is_probable_prime, get_bit_length
from .multi_secret_sharing_core import MultiSecretSharingCore

__all__ = [
    'GaloisField',
    'find_suitable_prime',
    'is_probable_prime',
    'get_bit_length',
    'MultiSecretSharingCore',
]


