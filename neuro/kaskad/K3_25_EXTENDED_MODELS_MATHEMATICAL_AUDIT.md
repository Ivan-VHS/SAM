# K3-ETM-25 · математический аудит

**Статус:** предварительный аудит сигнатур и конечных примеров; не независимая рецензия и не доказательство всех моделей.

| Model | Finite/analytic result | Evidence class | Next open obligation |
|---|---|---|---|
| K3-FD | dim_H(G)=0 | algebraic_identity | Задать IFS/предел и доказать закон масштабирования. |
| K3-TS | β₁=0 | algebraic_identity | Определить каноническое отображение профиля в комплекс. |
| K3-DC | A=0 ⇒ κ=0 | algebraic_identity | Зафиксировать единицы осей, края и веса интегральной кривизны. |
| K3-MCF | d_H=1 | algebraic_identity | Построить инъективное embedding; риманову версию отделить. |
| K3-KT | Jones polynomial undefined | algebraic_identity | Определить carry-trace→oriented-link и доказать корректность. |
| K3-OM | Lη(a)=[6,4] | algebraic_identity | Выбрать цель линзования и доказать любые дополнительные инварианты. |
| K3-HA | TV=10; нужен DFT | semantic_guard | Задать компрессор и доказать границу ошибки. |
| K3-GF | U₀=−2G | algebraic_identity | Задать φ и отдельный измерительный протокол для latency. |
| K3-CD | Pr+Pg+Pb=I | algebraic_identity | Построить проекторы из признаков K3 и доказать реконструкцию. |
| K3-SZ | Val=2000001; ⊥≠0 | semantic_guard | Задать recovery и side-information контракт. |
| K3-ED | I(A;Y₂)≤I(A;Y₁) | algebraic_identity | Задать распределение, канал шума и SNR-модель. |
| K3-NA | Π(raw)=[0,1]; Π²=Π | algebraic_identity | Доказать termination/confluence для точного входного класса. |
| K3-CC | carry=[1,1,1,1] | algebraic_identity | Доказать баланс, carry bounds и знаковую семантику. |
| K3-BR | Пик DFT ≠ доказательство resonance | semantic_guard | Задать возбуждение, демпфирование, отклик и критерий резонанса. |
| K3-QF | ΔVal=1000000 | semantic_guard | Сформулировать отдельную физическую/информационную задачу квантования. |
| K3-MT | π₂(x)=567234 | algebraic_identity | Доказать совместимость обратной системы и inverse-limit утверждение. |
| K3-SS | sgn(x)=−1,0,+1 | semantic_guard | Задать Spin(d)-геометрию, модуль и групповое действие. |
| K3-LP | |S₃|=6 | algebraic_identity | Определить подгруппу, сохраняющую нужную структуру K3. |
| K3-HE | −3000+3·1000=0 | algebraic_identity | Доказать termination/confluence и задать топологическую реализацию. |
| K3-CS | F(gf)=F(g)F(f); F(id)=id | algebraic_identity | Построить обе категории и функтор на морфизмах. |
| K3-TH | Qmin=8·kB·T·ln2 | semantic_guard | Связать операцию K3 с физическим стиранием. |
| K3-ID | H=log₂(1000)≈9.9657842847 | algebraic_identity | Задать датасет, оцениватель и статистическую неопределённость. |
| K3-CP | schedule respects dependency | algebraic_identity | Определить memory model и доказать корректность всех расписаний. |
| K3-ZT | RLE=[(1,1),(0,3),(4,1)]; Decode(RLE)=a | semantic_guard | Определить сериализованный формат и round-trip/стоимость. |
| K3-HP | ∂a=∂b=(1,2), Val differs by 7000 | semantic_guard | Задать класс генерации и доказать инъективность. |

Ключевые границы: конечный профиль не даёт нетривиальный фрактал; нули не создают гомологические циклы; кривизна не измеряет CPU cost; feature lens не сохраняет значение автоматически; частотный скачок не доказывает resonance; потенциальная функция не является физической силой; ноль, erasure и deletion различны; data processing ограничивает взаимную информацию, а не любую маргинальную энтропию; carry propagation не есть хаос; фактор-кольцо не поле; sign не spinor; rewrite reachability не homotopy; функтор требует двух категорий; Landauer относится к физическому стиранию; параллельная корректность требует всех допустимых расписаний; boundary recovery требует инъективности.

Для всех 25 моделей proof=`not_proved`, implementation=`not_implemented`, independent review=`not_reviewed`. Конечные свидетели не заменяют универсальных доказательств.
