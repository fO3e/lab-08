#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЛР 8. Хеш-таблица с отдельным цепочечным хешированием. Вариант 10.

Запуск: python lab08-hash-table-starter.py --variant N
"""
from __future__ import annotations

import argparse
import csv
import random
import statistics
import string
import time
from pathlib import Path

# ---------------------------------------------------------------------------
# 1. Хеш-функции для строковых ключей
# ---------------------------------------------------------------------------

P = 31  # основание полинома (простое число, близкое к размеру алфавита)


def poly_hash(key: str, mod: int) -> int:
    """Полиномиальный хеш строки по модулю mod.

    h(s) = (s[0]·P^(k-1) + s[1]·P^(k-2) + … + s[k-1]) mod mod,
    где s[i] — код символа (ord). Ожидаемое свойство: равномерное
    распределение ключей по бакетам (обосновать в отчёте).
    """
    result = 0
    for char in key:
        result = (result * P + ord(char)) % mod
    return result


def bad_hash(key: str, mod: int) -> int:
    """Заведомо плохая хеш-функция: только первый символ ключа.

    Все ключи с общим первым символом попадают в один бакет — используется
    в эксперименте с гистограммой длин цепочек как контрпример.
    """
    return (ord(key[0]) if key else 0) % mod


# ---------------------------------------------------------------------------
# 2. Хеш-таблица с отдельными цепочками
# ---------------------------------------------------------------------------


class HashTable:
    """Хеш-таблица: бакеты — списки пар (ключ, значение) (отдельные цепочки).

    Инварианты (проверяются в check_invariants):
      1) каждая пара лежит в бакете с индексом hash_fn(ключ, число бакетов);
      2) сумма длин всех цепочек равна len(таблицы);
      3) ключи внутри таблицы не повторяются.
    """

    INITIAL_CAPACITY = 8

    def __init__(self, capacity: int = INITIAL_CAPACITY, hash_fn=poly_hash,
                 max_load_factor: float = 0.75) -> None:
        if capacity <= 0:
            raise ValueError("capacity должна быть положительной")
        if max_load_factor <= 0:
            raise ValueError("max_load_factor должен быть положительным")
        self._buckets: list[list[tuple[str, object]]] = [[] for _ in range(capacity)]
        self._size = 0
        self._hash_fn = hash_fn
        # max_load_factor=float("inf") отключает rehash — нужно в эксперименте,
        # где коэффициент загрузки задаётся вручную
        self._max_load_factor = max_load_factor

    def _bucket_index(self, key: str) -> int:
        """Индекс бакета для ключа при текущем числе бакетов."""
        return self._hash_fn(key, len(self._buckets))

    @property
    def load_factor(self) -> float:
        """Коэффициент загрузки α = размер / число бакетов."""
        return self._size / len(self._buckets)

    def put(self, key: str, value: object) -> None:
        """Вставить пару или обновить значение существующего ключа.

        После вставки нового ключа при load_factor > max_load_factor
        вызвать _rehash(). Средняя сложность O(1), худшая O(n).
        """
        bucket = self._buckets[self._bucket_index(key)]
        for i, (stored_key, _stored_value) in enumerate(bucket):
            if stored_key == key:
                bucket[i] = (key, value)
                return

        bucket.append((key, value))
        self._size += 1
        if self.load_factor > self._max_load_factor:
            self._rehash()

    def get(self, key: str, default: object = None) -> object:
        """Вернуть значение по ключу или default, если ключа нет."""
        bucket = self._buckets[self._bucket_index(key)]
        for stored_key, stored_value in bucket:
            if stored_key == key:
                return stored_value
        return default

    def delete(self, key: str) -> None:
        """Удалить ключ; если ключа нет — возбудить KeyError."""
        bucket = self._buckets[self._bucket_index(key)]
        for i, (stored_key, _stored_value) in enumerate(bucket):
            if stored_key == key:
                del bucket[i]
                self._size -= 1
                return
        raise KeyError(key)

    def __len__(self) -> int:
        return self._size

    def _rehash(self) -> None:
        """Удвоить число бакетов и заново распределить все пары."""
        old_buckets = self._buckets
        self._buckets = [[] for _ in range(len(old_buckets) * 2)]
        for bucket in old_buckets:
            for key, value in bucket:
                new_index = self._bucket_index(key)
                self._buckets[new_index].append((key, value))

    def chain_lengths(self) -> list[int]:
        """Длины всех цепочек — сырьё для гистограммы."""
        return [len(bucket) for bucket in self._buckets]


# ---------------------------------------------------------------------------
# 3. Верификация: инварианты, граничные случаи, сверка с dict
# ---------------------------------------------------------------------------


def check_invariants(table: HashTable) -> None:
    """Программная проверка инвариантов таблицы (см. docstring HashTable)."""
    n_buckets = len(table._buckets)
    seen: set[str] = set()
    for i, bucket in enumerate(table._buckets):
        for key, _value in bucket:
            assert table._hash_fn(key, n_buckets) == i, \
                f"ключ {key!r} лежит не в своём бакете"
            assert key not in seen, f"ключ {key!r} встречается дважды"
            seen.add(key)
    assert sum(table.chain_lengths()) == len(table), \
        "сумма длин цепочек не равна размеру таблицы"


def random_keys(rng: random.Random, n: int, length: int = 8) -> list[str]:
    """n различных случайных строковых ключей фиксированной длины."""
    keys: set[str] = set()
    while len(keys) < n:
        keys.add("".join(rng.choice(string.ascii_lowercase) for _ in range(length)))
    return sorted(keys)


def self_check() -> None:
    """Граничные и типовые случаи + сверка поведения с эталоном dict."""
    t = HashTable()
    assert len(t) == 0
    assert t.get("нет") is None  # отсутствующий ключ -> default
    t.put("a", 1)
    t.put("a", 2)  # обновление значения, а не дубликат
    assert len(t) == 1 and t.get("a") == 2
    t.delete("a")
    assert len(t) == 0
    try:
        t.delete("a")
        raise AssertionError("delete отсутствующего ключа обязан дать KeyError")
    except KeyError:
        pass
    t.put("", "пустой ключ")
    assert t.get("") == "пустой ключ"
    check_invariants(t)

    # rehash: после массовой вставки α не превышает порога, ключи не теряются
    t = HashTable()
    rng = random.Random(0)
    for key in random_keys(rng, 100):
        t.put(key, 0)
    assert len(t) == 100 and t.load_factor <= t._max_load_factor
    check_invariants(t)

    # сверка с dict на последовательности случайных операций
    t, etalon = HashTable(), {}
    keys = random_keys(rng, 40)
    for _ in range(2000):
        key, op = rng.choice(keys), rng.random()
        if op < 0.5:
            value = rng.randint(0, 999)
            t.put(key, value)
            etalon[key] = value
        elif op < 0.8:
            assert t.get(key, -1) == etalon.get(key, -1)
        elif key in etalon:
            t.delete(key)
            del etalon[key]
        assert len(t) == len(etalon)
    check_invariants(t)
    print("self_check: OK")


# ---------------------------------------------------------------------------
# 4. Эксперимент: гистограмма длин цепочек для двух хеш-функций
# ---------------------------------------------------------------------------


def chain_length_experiment(seed: int, output_dir: Path,
                            n_keys: int = 2000, capacity: int = 512
                            ) -> tuple[list[dict[str, object]], dict[str, list[int]]]:
    """Распределение длин цепочек: poly_hash против bad_hash на одном наборе ключей."""
    rng = random.Random(seed)
    keys = random_keys(rng, n_keys)
    rows: list[dict[str, object]] = []
    all_lengths: dict[str, list[int]] = {}
    for name, fn in [("poly_hash", poly_hash), ("bad_hash", bad_hash)]:
        # ёмкость фиксирована (rehash отключён), чтобы гистограммы были сравнимы
        table = HashTable(capacity=capacity, hash_fn=fn, max_load_factor=float("inf"))
        for key in keys:
            table.put(key, 0)
        check_invariants(table)
        lengths = table.chain_lengths()
        all_lengths[name] = lengths
        for bucket_index, chain_length in enumerate(lengths):
            rows.append({
                "hash_function": name,
                "bucket_index": bucket_index,
                "chain_length": chain_length,
            })
        print(f"{name}: max цепочка = {max(lengths)}, "
              f"пустых бакетов = {lengths.count(0)} из {capacity}")
    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / "lab08-chain-lengths.csv").open(
            "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows, all_lengths


# ---------------------------------------------------------------------------
# 5. Бенчмарк: среднее время операций от α (методика — docs/reproducibility.md)
# ---------------------------------------------------------------------------

ALPHAS = [0.1, 0.25, 0.5, 0.75, 1.0, 2.0]
CAPACITY = 4096  # фиксированная ёмкость: α регулируется числом ключей
N_PROBES = 1000  # число операций get в одном замере
N_PUTS = 500     # число новых ключей put в одном замере
REPEATS = 5


def bench(fn) -> float:
    """Медиана времени выполнения fn() по REPEATS запускам, с прогревом."""
    fn()  # прогрев — не учитывается
    times = []
    for _ in range(REPEATS):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    return statistics.median(times)


def bench_factory(make_operation) -> float:
    """Медиана для изменяющей структуру операции: подготовка структуры
    выполняется перед каждым повтором и не входит в измеряемое время."""
    make_operation()()  # прогрев
    times = []
    for _ in range(REPEATS):
        operation = make_operation()
        t0 = time.perf_counter()
        operation()
        times.append(time.perf_counter() - t0)
    return statistics.median(times)


def run_benchmarks(seed: int, output_dir: Path) -> list[dict[str, object]]:
    """Медианное время get/put при разных α и сравнение с dict."""
    rng = random.Random(seed)
    rows: list[dict[str, object]] = []
    print("\nмедианное время операций, мкс/операция:")
    for alpha in ALPHAS:
        n = int(CAPACITY * alpha)
        keys = random_keys(rng, n)
        put_keys = random_keys(rng, N_PUTS, length=12)
        table = HashTable(capacity=CAPACITY, max_load_factor=float("inf"))
        etalon = {}
        for key in keys:
            table.put(key, 0)
            etalon[key] = 0
        probes = [rng.choice(keys) for _ in range(N_PROBES)]

        def probe_table() -> None:
            for key in probes:
                table.get(key)

        def probe_dict() -> None:
            for key in probes:
                etalon.get(key)

        t_table = bench(probe_table) / N_PROBES * 1e6
        t_dict = bench(probe_dict) / N_PROBES * 1e6

        def make_table_put():
            prepared = HashTable(capacity=CAPACITY,
                                 max_load_factor=float("inf"))
            for base_key in keys:
                prepared.put(base_key, 0)

            def operation() -> None:
                for new_key in put_keys:
                    prepared.put(new_key, 1)
            return operation

        def make_dict_put():
            prepared = {key: 0 for key in keys}

            def operation() -> None:
                for new_key in put_keys:
                    prepared[new_key] = 1
            return operation

        p_table = bench_factory(make_table_put) / N_PUTS * 1e6
        p_dict = bench_factory(make_dict_put) / N_PUTS * 1e6
        print(f"  α={alpha:>4}  get: HashTable={t_table:8.3f}, "
              f"dict={t_dict:8.3f}; put: HashTable={p_table:8.3f}, "
              f"dict={p_dict:8.3f}")
        for operation, own_time, dict_time in (
                ("get", t_table, t_dict), ("put", p_table, p_dict)):
            rows.extend([
                {"alpha": alpha, "operation": operation,
                 "structure": "HashTable", "median_us_per_op": own_time},
                {"alpha": alpha, "operation": operation,
                 "structure": "dict", "median_us_per_op": dict_time},
            ])

    with (output_dir / "lab08-benchmarks.csv").open(
            "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows


def make_graphs(chain_data: dict[str, list[int]],
                benchmark_rows: list[dict[str, object]], path: Path) -> None:
    """Гистограммы цепочек и графики времени get/put от alpha."""
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    for ax, name, title in (
            (axes[0, 0], "poly_hash", "Хорошая полиномиальная хеш-функция"),
            (axes[0, 1], "bad_hash", "Плохая функция: первый символ")):
        lengths = chain_data[name]
        bins = range(0, max(lengths) + 2)
        ax.hist(lengths, bins=bins, align="left", rwidth=0.85)
        ax.set_title(title)
        ax.set_xlabel("длина цепочки")
        ax.set_ylabel("число бакетов")
        ax.set_yscale("log")
        ax.grid(True, axis="y", alpha=0.3)

    for col, operation in enumerate(("get", "put")):
        ax = axes[1, col]
        for structure in ("HashTable", "dict"):
            subset = [r for r in benchmark_rows
                      if r["operation"] == operation
                      and r["structure"] == structure]
            ax.plot([float(r["alpha"]) for r in subset],
                    [float(r["median_us_per_op"]) for r in subset],
                    marker="o", label=structure)
        ax.set_title(f"Медианное время {operation} от коэффициента загрузки")
        ax.set_xlabel("коэффициент загрузки alpha")
        ax.set_ylabel("мкс на операцию")
        ax.set_yscale("log")
        ax.grid(True, which="both", alpha=0.3)
        ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--variant", type=int, required=True, help="номер варианта")
    ap.add_argument("--output-dir", type=Path, default=Path("lab08-output"))
    args = ap.parse_args()
    seed = 30 + args.variant
    random.seed(seed)
    self_check()
    _chain_rows, chain_data = chain_length_experiment(seed, args.output_dir)
    benchmark_rows = run_benchmarks(seed, args.output_dir)
    make_graphs(chain_data, benchmark_rows,
                args.output_dir / "lab08-graphs.png")


if __name__ == "__main__":
    main()
