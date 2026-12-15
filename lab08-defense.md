# Как код ЛР 8 работает внутри

## Где физически хранятся данные

```python
self._buckets = [[] for _ in range(capacity)]
```

Создаётся список бакетов. Каждый бакет — отдельный список пар:

```python
(key, value)
```

Если ёмкость равна восьми, таблица сначала выглядит как восемь пустых списков.

## Как вычисляется бакет

```python
def _bucket_index(self, key):
    return self._hash_fn(key, len(self._buckets))
```

Хеш-функция возвращает число от нуля до количества бакетов минус один. Это индекс единственной цепочки, которую нужно просмотреть.

## Как работает `put`

```python
bucket = self._buckets[self._bucket_index(key)]
```

Сначала выбирается нужная цепочка. Затем код просматривает её:

```python
for i, (stored_key, _stored_value) in enumerate(bucket):
    if stored_key == key:
        bucket[i] = (key, value)
        return
```

Если ключ найден, заменяется вся пара. `_size` не увеличивается, потому что нового ключа не появилось.

Если ключа не было:

```python
bucket.append((key, value))
self._size += 1
```

После этого проверяется коэффициент загрузки:

```python
if self.load_factor > self._max_load_factor:
    self._rehash()
```

## Как работает `get`

Вычисляется бакет и перебирается только его цепочка. Совпавший ключ возвращает значение. Если цепочка закончилась, возвращается `default`.

## Как работает `delete`

Код находит позицию пары внутри цепочки и выполняет:

```python
del bucket[i]
self._size -= 1
```

Остальные бакеты не затрагиваются. Если ключа нет, выполняется:

```python
raise KeyError(key)
```

## Как работает rehash

Старый массив бакетов сохраняется, а новый создаётся вдвое больше:

```python
old_buckets = self._buckets
self._buckets = [[] for _ in range(len(old_buckets) * 2)]
```

Затем каждая старая пара переносится:

```python
for bucket in old_buckets:
    for key, value in bucket:
        new_index = self._bucket_index(key)
        self._buckets[new_index].append((key, value))
```

Нельзя просто оставить пары на прежних местах: в хеше используется новое количество бакетов, поэтому индекс ключа может измениться.

## Почему плохой хеш даёт длинные цепочки

```python
return ord(key[0]) % mod
```

Он смотрит только на первый символ. Все ключи, начинающиеся с `a`, попадут в один бакет, с `b` — в другой. Остальные символы ключа вообще не влияют на индекс.

## Что могут попросить показать

- обновление без дубликата: `bucket[i] = (key, value)`;
- добавление нового ключа: `bucket.append((key, value))`;
- формула α: `self._size / len(self._buckets)`;
- условие rehash: `load_factor > 0.75`;
- перенос по новому хешу: `new_index = self._bucket_index(key)`;
- проверка размера: `sum(table.chain_lengths()) == len(table)`.
