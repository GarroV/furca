#!/usr/bin/env python3
"""Allocate a decision ID without a branch-local counter (Python standard library)."""
from uuid import uuid4

if __name__ == "__main__":
    print("D-" + uuid4().hex)
