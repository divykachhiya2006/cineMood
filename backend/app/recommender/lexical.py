"""Sparse TF-IDF cosine retrieval without native scikit-learn dependencies."""

import math
import re
from collections import Counter, defaultdict

import numpy as np

STOP = set("a an the and of to in is for with on at by i want something movie film watch".split())


def tokens(text):
    return [t for t in re.findall(r"\b\w{2,}\b", text.casefold()) if t not in STOP]


class Tfidf:
    def __init__(self, texts):
        bags = [Counter(tokens(text)) for text in texts]
        frequency = Counter(t for bag in bags for t in bag)
        self.idf = {t: math.log((len(bags) + 1) / (n + 1)) + 1 for t, n in frequency.items()}
        self.documents = [self.vector(bag) for bag in bags]
        self.postings = defaultdict(list)
        for index, vector in enumerate(self.documents):
            for term, value in vector.items():
                self.postings[term].append((index, value))

    def vector(self, text):
        bag = text if isinstance(text, Counter) else Counter(tokens(text))
        vector = {t: (1 + math.log(n)) * self.idf[t] for t, n in bag.items() if t in self.idf}
        length = math.sqrt(sum(v * v for v in vector.values())) or 1
        return {t: v / length for t, v in vector.items()}

    def similarities(self, vector):
        scores = np.zeros(len(self.documents))
        for term, value in vector.items():
            for index, weight in self.postings[term]:
                scores[index] += value * weight
        return scores
