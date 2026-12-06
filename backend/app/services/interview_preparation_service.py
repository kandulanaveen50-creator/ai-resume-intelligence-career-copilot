import re
from dataclasses import dataclass, replace
from difflib import SequenceMatcher
from math import ceil
from typing import Any

from app.nlp.skills import extract_skills
from app.services.job_matching_service import extract_job_skills


@dataclass(frozen=True)
class KnowledgeCard:
    concept: str
    question: str
    answer: str
    important_points: tuple[str, ...]
    interview_tip: str
    difficulty: str = "intermediate"


@dataclass(frozen=True)
class ProjectMethod:
    concept: str
    markers: tuple[str, ...]
    question: str
    answer: str
    important_points: tuple[str, ...]
    interview_tip: str


@dataclass(frozen=True)
class ProjectEvidence:
    title: str | None
    lines: tuple[str, ...]


def _bank_cards(
    bank_name: str,
    entries: tuple[tuple[str, str, str, tuple[str, ...], str, str], ...],
) -> tuple[KnowledgeCard, ...]:
    return tuple(
        KnowledgeCard(
            f"{bank_name}:{concept}",
            question,
            answer,
            points,
            tip,
            difficulty,
        )
        for concept, question, answer, points, tip, difficulty in entries
    )


TECHNICAL_QUESTION_BANK: dict[str, tuple[KnowledgeCard, ...]] = {
    "python": (
        KnowledgeCard(
            "python:list-tuple",
            "What is the difference between a list and a tuple in Python?",
            "A list is mutable, so items can be added, removed, or replaced. A tuple is an immutable container, which makes it useful for a fixed group of values. For example, `[1, 2]` can use `append`, while `(1, 2)` cannot. A tuple can still contain a mutable object.",
            ("Lists are mutable; tuples are immutable containers.", "Choose based on whether the collection itself needs to change."),
            "Mention the tuple-with-a-mutable-item caveat if the interviewer asks for nuance.",
        ),
        KnowledgeCard(
            "python:mutable-immutable",
            "What do mutable and immutable objects mean in Python?",
            "A mutable object can change in place after it is created; a list or dictionary is an example. An immutable object cannot be changed in place; integers and strings are examples. Rebinding a variable name is different from changing the object it refers to.",
            ("Lists and dictionaries are mutable.", "Strings and integers are immutable.", "Assignment can rebind a name without mutating an object."),
            "Use one example of each and distinguish object mutation from variable reassignment.",
        ),
        KnowledgeCard(
            "python:decorators",
            "What is a decorator in Python, and when might you use one?",
            "A decorator is a callable that takes a function or class and returns a wrapped or modified version. The `@decorator` syntax applies that transformation when the function is defined. A decorator can add reusable behavior such as timing or access checks without repeating that behavior in every function.",
            ("A decorator wraps or transforms a callable.", "`@name` is shorthand for applying the decorator.", "It can keep cross-cutting behavior reusable."),
            "Describe the wrapped function and the added behavior; avoid claiming you built a decorator unless you did.",
        ),
        KnowledgeCard(
            "python:exceptions",
            "How does exception handling work in Python?",
            "Code that may raise an exception goes in `try`. A matching `except` block handles a specific failure; `else` runs when the `try` block succeeds, and `finally` runs during cleanup whether or not an exception occurred. `raise` can signal or re-raise an error.",
            ("Catch specific exception types.", "Use `finally` for cleanup.", "Do not hide failures with a broad, empty handler."),
            "Explain what should happen after the error, not only how to catch it.",
        ),
        KnowledgeCard(
            "python:copy",
            "What is the difference between a shallow copy and a deep copy?",
            "A shallow copy creates a new outer container but keeps references to nested objects. A deep copy recursively copies nested objects as well. If a nested list is shared by a shallow copy, changing that nested list can be visible through both outer containers.",
            ("Shallow copy duplicates only the outer container.", "Deep copy recursively copies nested objects.", "A shallow copy may share nested mutable values."),
            "Use a nested-list example to show why the distinction matters.",
        ),
        KnowledgeCard(
            "python:dictionary",
            "How does a Python dictionary work, and what is a hash map?",
            "A Python dictionary stores key-value pairs and uses hashing to locate a key. Lookup, insertion, and removal are typically close to constant time on average, although collisions and resizing affect actual behavior. Keys must be hashable.",
            ("A dictionary maps keys to values.", "Keys must be hashable.", "Average-case lookup is typically O(1), not a worst-case guarantee."),
            "State the average-case qualification rather than promising constant time in every case.",
        ),
        KnowledgeCard(
            "python:generators",
            "What is a generator, and how does `yield` differ from `return`?",
            "A generator produces values lazily. Calling a generator function returns an iterator, and each `yield` provides the next value while preserving the function's state for the next iteration. `return` ends the function rather than producing another yielded item.",
            ("Generators produce values on demand.", "`yield` pauses and preserves state.", "Lazy iteration can avoid materializing a full sequence."),
            "Use a generator when values can be processed one at a time; do not claim a speed improvement without measuring it.",
        ),
        KnowledgeCard(
            "python:comprehensions",
            "When would you use a list comprehension in Python?",
            "A list comprehension creates a list by applying an expression to items from an iterable, optionally filtering them. For example, `[word.lower() for word in words if word]` creates a list of lowercase non-empty words. A regular loop is clearer when the logic becomes complicated or has side effects.",
            ("It combines iteration, transformation, and optional filtering.", "It creates a list eagerly.", "Prefer a loop when it improves readability."),
            "Keep the expression short enough to read at a glance.",
        ),
        KnowledgeCard(
            "python:identity-equality",
            "What is the difference between `==` and `is` in Python?",
            "`==` checks whether two values compare as equal. `is` checks whether two references point to the exact same object. Use `is None` for the conventional identity check against `None`; do not use `is` as a general substitute for equality.",
            ("`==` compares values.", "`is` compares object identity.", "Use `is None` for the `None` check."),
            "Give a small example where two separate lists are equal with `==` but not identical with `is`.",
        ),
        KnowledgeCard(
            "python:context-manager",
            "What does a context manager do in Python?",
            "A context manager manages setup and cleanup around a block of code. The `with` statement enters the context and ensures its exit logic runs when the block finishes, including when an exception occurs. Files are a common example because they should be closed reliably.",
            ("`with` brackets a managed block.", "Cleanup is performed on exit.", "Files are a common use case."),
            "Explain which resource needs cleanup and how `with` makes that reliable.",
        ),
    ),
    "machine learning": (
        KnowledgeCard(
            "ml:supervised-unsupervised",
            "Explain the difference between supervised and unsupervised learning.",
            "Supervised learning uses examples with target labels or values to learn a mapping from inputs to outputs. Unsupervised learning looks for structure in data without a supplied target, such as grouping similar records. The right approach depends on the question and available data.",
            ("Supervised data includes target values.", "Unsupervised methods seek structure without supplied targets.", "The task determines the method."),
            "State what the target is in a concrete example before naming an algorithm.",
        ),
        KnowledgeCard(
            "ml:overfitting",
            "What is overfitting, and how can you recognize it?",
            "Overfitting occurs when a model fits peculiarities of its training data instead of patterns that generalize. A common warning is strong training performance paired with noticeably weaker validation performance. More data, regularization, simpler models, or careful feature selection may help, depending on the cause.",
            ("Compare training and validation behavior.", "Overfitting harms generalization.", "Choose mitigation based on evidence, not by default."),
            "Explain how you would detect it before suggesting a remedy.",
        ),
        KnowledgeCard(
            "ml:bias-variance",
            "Explain the bias-variance trade-off.",
            "Bias is error from assumptions that are too restrictive; variance is sensitivity to the particular training sample. A model that is too simple can underfit, while one that is too flexible can overfit. Model selection and validation help balance these errors for the task.",
            ("High bias is associated with underfitting.", "High variance is associated with sensitivity and overfitting.", "Use validation evidence to compare models."),
            "Connect the terms to training and validation behavior rather than memorizing a definition only.",
        ),
        KnowledgeCard(
            "ml:classification-regression",
            "What is the difference between classification and regression?",
            "Classification predicts a category, such as a label. Regression predicts a numeric value, such as a temperature. The target type and evaluation metric should match the task; a numeric encoding of categories does not automatically make a task regression.",
            ("Classification predicts categories.", "Regression predicts numeric values.", "Choose metrics that match the target and task."),
            "Give one target variable for each type and name an appropriate metric if asked.",
        ),
        KnowledgeCard(
            "ml:decision-tree",
            "How does a decision tree make a prediction?",
            "A decision tree repeatedly splits examples using feature-based rules. A prediction follows the rules from the root to a leaf, where a class or numeric estimate is produced. Trees are interpretable, but an unconstrained tree can overfit.",
            ("Internal nodes test feature conditions.", "A path ends at a leaf prediction.", "Depth and minimum-sample limits can control complexity."),
            "Walk through one split and explain how a new example reaches a leaf.",
        ),
        KnowledgeCard(
            "ml:data-splits",
            "Why do machine-learning workflows use training, validation, and test sets?",
            "The training set fits model parameters. A validation set supports choices such as hyperparameters, while a test set estimates final performance after those choices are made. Repeatedly tuning against the test set leaks information and makes its estimate optimistic.",
            ("Train fits parameters.", "Validation supports model selection.", "Keep the test set independent until final evaluation."),
            "Explain how you kept the test set separate during model selection.",
        ),
        KnowledgeCard(
            "ml:data-leakage",
            "What is data leakage in machine learning?",
            "Data leakage happens when information unavailable at prediction time influences training or evaluation. Examples include using a future outcome as a feature or preprocessing the full dataset before splitting. It can produce misleadingly strong validation scores.",
            ("Leakage uses information unavailable at prediction time.", "Split before fitting preprocessing steps.", "Review feature timing and data boundaries."),
            "Describe a realistic leakage path for the data, not only the definition.",
        ),
        KnowledgeCard(
            "ml:cross-validation",
            "What is cross-validation, and what does it help estimate?",
            "In k-fold cross-validation, data is divided into k folds. The model is trained on k−1 folds and evaluated on the remaining fold, repeating until every fold has served as validation. The results show how performance varies across splits; they do not replace a final untouched test set when one is needed.",
            ("Each fold takes a turn as validation.", "Compare scores across folds.", "Keep a final test set separate when appropriate."),
            "Mention grouping or time-based splitting when ordinary random folds would leak related samples.",
        ),
        KnowledgeCard(
            "ml:precision-recall",
            "When would precision matter more than recall, and when might recall matter more?",
            "Precision asks what fraction of predicted positives are truly positive; recall asks what fraction of all actual positives were found. Precision matters when false alarms are costly, while recall matters when missing a true case is costly. The trade-off depends on the application.",
            ("Precision concerns false positives among predicted positives.", "Recall concerns false negatives among actual positives.", "Choose the priority from the cost of each error."),
            "Tie the metric choice to the consequences of false positives and false negatives.",
        ),
        KnowledgeCard(
            "ml:feature-scaling",
            "Why might feature scaling be important for a machine-learning model?",
            "Feature scaling places numeric inputs on comparable ranges. It can matter for distance-based methods and gradient-based optimization, where large-scale features can dominate distances or updates. Tree-based models are generally less sensitive to monotonic feature scaling.",
            ("Scaling can affect distances and optimization.", "Fit scaling parameters on training data only.", "Not every model needs the same preprocessing."),
            "Name the model family and explain why scale matters for that method.",
        ),
    ),
    "sql": (
        KnowledgeCard(
            "sql:primary-foreign-keys",
            "Explain primary keys and foreign keys in a relational database.",
            "A primary key uniquely identifies a row in its table. A foreign key references a key in another table and helps enforce relationships between rows. Constraints can prevent duplicate identifiers or references to rows that do not exist.",
            ("Primary key identifies a row.", "Foreign key represents a reference.", "Constraints help preserve referential integrity."),
            "Use a parent-and-child table example, such as customers and orders.",
        ),
        KnowledgeCard(
            "sql:where-having",
            "What is the difference between `WHERE` and `HAVING`?",
            "`WHERE` filters rows before grouping and aggregation. `HAVING` filters groups after `GROUP BY`, so it can apply conditions to aggregate results such as `COUNT(*)`. Use `WHERE` for row conditions when possible.",
            ("`WHERE` filters input rows.", "`HAVING` filters grouped results.", "Aggregate conditions belong in `HAVING`."),
            "Explain the order of filtering and aggregation with a short query example.",
        ),
        KnowledgeCard(
            "sql:joins",
            "Explain the difference between INNER, LEFT, RIGHT, and FULL joins.",
            "An INNER JOIN keeps rows with matching join keys on both sides. A LEFT JOIN keeps every left-side row and fills unmatched right-side columns with NULL. RIGHT is the mirror image; FULL keeps unmatched rows from both sides where supported.",
            ("INNER keeps matches.", "LEFT preserves all left rows.", "RIGHT and FULL preserve unmatched rows from the right or both sides."),
            "Draw or describe which table's rows must remain before choosing a join.",
        ),
        KnowledgeCard(
            "sql:group-by",
            "How does `GROUP BY` work with aggregate functions?",
            "`GROUP BY` partitions rows into groups that share the selected key values. Aggregate functions such as `COUNT`, `SUM`, or `AVG` calculate a result for each group. Non-aggregated selected columns generally need to be part of the grouping keys, subject to database rules.",
            ("Grouping creates one result group per key combination.", "Aggregates calculate values per group.", "Use `HAVING` to filter aggregate results."),
            "State the desired row-level output before writing the grouping keys.",
        ),
        KnowledgeCard(
            "sql:index",
            "What is a database index, and what trade-off does it introduce?",
            "An index is an auxiliary structure that can help the database locate rows without scanning the entire table. It can speed up suitable reads, but uses storage and may add work to inserts, updates, and deletes. The query plan and workload determine whether an index helps.",
            ("Indexes can accelerate suitable lookups.", "They consume storage.", "Writes may become more expensive."),
            "Use an execution plan and representative workload rather than indexing every column.",
        ),
        KnowledgeCard(
            "sql:null",
            "How should SQL queries test for NULL values?",
            "NULL represents an unknown or missing value, so ordinary equality comparisons with NULL do not evaluate to true. Use `IS NULL` or `IS NOT NULL`. SQL's three-valued logic also affects compound conditions and aggregates.",
            ("Use `IS NULL`, not `= NULL`.", "NULL is not the same as zero or an empty string.", "Consider three-valued logic in conditions."),
            "Check how NULL values affect the full condition, not just one comparison.",
        ),
        KnowledgeCard(
            "sql:transactions",
            "What are the ACID properties of a database transaction?",
            "ACID describes atomicity, consistency, isolation, and durability. Together these properties describe a transaction that is treated as a unit, preserves constraints, behaves safely alongside concurrent work, and remains committed after completion according to the database's durability guarantees.",
            ("Atomicity treats work as a unit.", "Consistency preserves valid states.", "Isolation and durability address concurrency and persistence."),
            "Use a transaction example and relate each property to that operation.",
        ),
        KnowledgeCard(
            "sql:subquery",
            "What is a SQL subquery, and when might it be useful?",
            "A subquery is a query nested inside another query. It can provide a value set or derived table for filtering, comparison, or joining. A join or common table expression may be clearer or faster for some cases, so check readability and the execution plan.",
            ("A subquery is nested within another query.", "It can supply values or a derived result.", "Compare alternatives for clarity and performance."),
            "Explain what data the inner query returns and how the outer query uses it.",
        ),
    ),
    "data structures": (
        KnowledgeCard(
            "ds:array-linked-list",
            "How do arrays and linked lists differ?",
            "An array stores elements in indexed positions and typically provides fast indexed access. A linked list stores nodes connected by references; inserting after a known node can be inexpensive, but finding a position usually requires traversal. Actual performance depends on the operation and implementation.",
            ("Arrays support indexed access.", "Linked lists connect nodes with references.", "Compare the operation and memory model."),
            "Avoid saying one structure is always faster; specify which operation you mean.",
        ),
        KnowledgeCard(
            "ds:stack-queue",
            "Explain the difference between a stack and a queue.",
            "A stack is last-in, first-out: the most recently added item is removed first. A queue is first-in, first-out: the earliest item is removed first. Stacks suit nested or backtracking work; queues suit ordered processing.",
            ("Stack: LIFO.", "Queue: FIFO.", "Choose by the order items must be processed."),
            "Trace the order of two inserted items to make the distinction clear.",
        ),
        KnowledgeCard(
            "ds:hash-map",
            "What is a hash map, and what are its typical lookup characteristics?",
            "A hash map uses a hash function to map keys to storage locations. Lookup, insertion, and removal are typically O(1) on average, while collisions and resizing can affect performance. Keys must have stable equality and hashing behavior while stored.",
            ("Keys are mapped by hashing.", "Average-case operations are typically O(1).", "Collisions affect worst-case behavior."),
            "State average-case complexity and mention collision handling.",
        ),
        KnowledgeCard(
            "complexity:big-o",
            "What does Big-O notation describe?",
            "Big-O describes how an algorithm's resource use grows with input size, ignoring constants and lower-order terms. For example, a single pass through n items is O(n), while comparing every pair is often O(n²). It describes growth, not exact runtime.",
            ("It describes asymptotic growth.", "Input size is the variable.", "It does not give an exact wall-clock time."),
            "State the input size and the operation that drives the growth.",
        ),
        KnowledgeCard(
            "complexity:binary-search",
            "What is the time complexity of binary search, and what condition does it require?",
            "Binary search repeatedly halves the remaining search interval, so it takes O(log n) comparisons. It requires the input to be ordered according to the search key. Applying it to unsorted data without preparing that order is incorrect.",
            ("The search space is halved each step.", "Time is O(log n).", "The collection must be ordered."),
            "Mention the sorted-input requirement before discussing the complexity.",
        ),
        KnowledgeCard(
            "ds:set",
            "When would you use a set instead of a list?",
            "A set represents unique hashable values and supports efficient membership checks on average. A list preserves sequence order and can contain duplicates. Use a set when uniqueness or membership is the main need, and a list when order or repeated items matter.",
            ("Sets contain unique hashable items.", "Lists preserve sequence and duplicates.", "Membership in a set is typically O(1) on average."),
            "Check whether order matters before replacing a list with a set.",
        ),
        KnowledgeCard(
            "ds:tree-heap",
            "How does a binary search tree differ from a binary heap?",
            "A binary search tree orders keys so left-subtree keys precede a node and right-subtree keys follow it, supporting ordered lookup when balanced. A binary heap only guarantees parent-child priority order, which supports efficient access to the minimum or maximum but not arbitrary ordered search.",
            ("BST ordering supports search and traversal.", "Heap ordering supports priority access.", "Balance affects BST performance."),
            "Compare the invariant each structure maintains and the operations it optimizes.",
        ),
    ),
    "algorithms": (
        KnowledgeCard(
            "complexity:big-o",
            "What does Big-O notation describe?",
            "Big-O describes how an algorithm's resource use grows with input size, ignoring constants and lower-order terms. A single pass through n items is O(n); a nested comparison of every pair is often O(n²). It describes growth, not exact runtime.",
            ("It describes asymptotic growth.", "Name the input size.", "It does not predict exact wall-clock time."),
            "Walk through the dominant operation to justify the complexity.",
        ),
        KnowledgeCard(
            "complexity:binary-search",
            "How does binary search work, and what is its time complexity?",
            "Binary search checks the middle item of an ordered range and discards the half that cannot contain the target. Repeating this halves the search space, giving O(log n) comparisons. The input must be ordered by the search key.",
            ("Compare with the midpoint.", "Discard half the search range each step.", "Requires ordered input; O(log n) time."),
            "State the input-order requirement and the condition for terminating the search.",
        ),
        KnowledgeCard(
            "algorithm:recursion",
            "What are the base case and recursive case in a recursive algorithm?",
            "The base case stops recursion for a small or completed input. The recursive case reduces the problem and calls the function again. Without progress toward a base case, recursion can continue indefinitely or exceed the call stack.",
            ("Base case terminates.", "Recursive case reduces the problem.", "Each call should make measurable progress."),
            "Trace one small input through both cases.",
        ),
        KnowledgeCard(
            "algorithm:sorting",
            "How would you compare a simple quadratic sort with an O(n log n) sort?",
            "A quadratic comparison sort performs work proportional to n² in typical or worst-case analyses, while common comparison sorts such as merge sort have O(n log n) time. For small inputs, constant factors and memory use also matter; choose based on constraints and measured behavior.",
            ("Compare asymptotic time.", "Consider memory and stability requirements.", "Input size and constraints affect the choice."),
            "Name the specific algorithms and whether your complexity claim is average or worst case.",
        ),
        KnowledgeCard(
            "algorithm:recursion-iteration",
            "What trade-offs can exist between an iterative and a recursive solution?",
            "Both approaches can express repeated work. Recursion can mirror a tree or divide-and-conquer structure, while iteration may use explicit state and avoid call-stack depth. Readability, input depth, and language limits help determine the better fit.",
            ("Compare clarity for the problem.", "Consider call-stack usage.", "Both can implement the same recurrence."),
            "Explain the problem structure and any stack-depth constraints.",
        ),
    ),
    "object-oriented programming": (
        KnowledgeCard(
            "oop:encapsulation",
            "What is encapsulation in object-oriented programming?",
            "Encapsulation groups data with operations that use it and provides a controlled interface to that state. It can protect invariants by limiting how callers change internal details. It is not simply making every field private.",
            ("Group related state and behavior.", "Expose a deliberate interface.", "Protect invariants."),
            "Use an example of a rule the object's interface helps preserve.",
        ),
        KnowledgeCard(
            "oop:inheritance-composition",
            "When might composition be preferable to inheritance?",
            "Composition builds behavior by combining objects that perform specific roles. Inheritance expresses an is-a relationship and shares behavior through a type hierarchy. Composition can reduce tight coupling when a class only needs to use another component's capability.",
            ("Inheritance models an is-a relationship.", "Composition combines capabilities.", "Choose based on the domain relationship and change needs."),
            "Describe the relationship between the types before choosing inheritance.",
        ),
        KnowledgeCard(
            "oop:polymorphism",
            "What is polymorphism in object-oriented programming?",
            "Polymorphism lets different types be used through a common interface while each type provides its own behavior. A caller can depend on the interface rather than branching on every concrete type.",
            ("Common interface.", "Different implementations.", "Callers can avoid type-specific branching."),
            "Use a small interface-and-implementation example.",
        ),
        KnowledgeCard(
            "oop:solid",
            "What problem does the single-responsibility principle try to prevent?",
            "The single-responsibility principle encourages a module or class to have one focused reason to change. It aims to keep unrelated concerns from becoming tightly coupled. It is a design guideline, not a rule that every class must contain only one method.",
            ("Keep responsibilities cohesive.", "Reduce unrelated reasons to change.", "Apply the principle pragmatically."),
            "Explain the actual change pressure rather than splitting code only to satisfy a slogan.",
        ),
    ),
    "natural language processing": (
        KnowledgeCard(
            "nlp:tokenization",
            "What is tokenization in natural language processing?",
            "Tokenization divides text into units such as words, subwords, or characters. The choice affects vocabulary size and how a model represents rare or compound terms. Modern models often use subword tokenizers.",
            ("Tokens are the model's text units.", "Word, subword, and character tokenization differ.", "Tokenization affects vocabulary and sequence length."),
            "Name the tokenizer or unit only if it is actually part of the system being discussed.",
        ),
        KnowledgeCard(
            "nlp:stemming-lemmatization",
            "How do stemming and lemmatization differ?",
            "Stemming applies heuristic rules to reduce a word, sometimes producing a non-word. Lemmatization uses linguistic information to return a base dictionary form. The appropriate choice depends on the language and application.",
            ("Stemming is often rule-based truncation.", "Lemmatization aims for a valid lemma.", "Both trade detail for normalization."),
            "Show one example and explain whether grammatical meaning is retained.",
        ),
        KnowledgeCard(
            "nlp:embeddings",
            "What is a word or sentence embedding?",
            "An embedding maps a token, word, or text span to a numeric vector. The vector can encode useful patterns learned from data, so related usages may have similar representations. Similarity is model- and task-dependent; embeddings do not guarantee that two texts mean the same thing.",
            ("Text is mapped to a vector.", "Similarity depends on the learned representation.", "Embeddings can capture patterns but are not factual guarantees."),
            "Distinguish a similarity score from proof that two statements are equivalent.",
        ),
        KnowledgeCard(
            "nlp:precision-recall",
            "How do precision and recall help evaluate a text classifier?",
            "Precision measures the fraction of predicted positives that are correct; recall measures the fraction of actual positives that were found. A text classifier may trade one for the other by changing its threshold. The more important metric depends on the cost of each error.",
            ("Precision reflects false-positive cost.", "Recall reflects false-negative cost.", "Choose based on the application's error costs."),
            "Connect metric choice to the consequences of misclassifying the text.",
        ),
    ),
    "computer vision": (
        KnowledgeCard(
            "cv:classification-detection-segmentation",
            "How do image classification, object detection, and segmentation differ?",
            "Image classification assigns labels to an image. Object detection predicts labeled bounding boxes for objects. Segmentation assigns labels to individual pixels or regions. The required output determines which task formulation is appropriate.",
            ("Classification labels an image.", "Detection locates objects with boxes.", "Segmentation labels pixels or regions."),
            "Start with the exact output the application needs.",
        ),
        KnowledgeCard(
            "cv:convolution",
            "What does a convolutional layer do in an image model?",
            "A convolutional layer applies learned filters across local regions of an input. Shared filter weights can detect local patterns such as edges or textures and produce feature maps. The learned filters are not guaranteed to correspond to a human-interpretable concept.",
            ("Filters scan local regions.", "Shared weights produce feature maps.", "Interpret learned features cautiously."),
            "Explain the input, filter, and resulting feature map.",
        ),
        KnowledgeCard(
            "cv:augmentation",
            "What is data augmentation in computer vision?",
            "Data augmentation creates training variations, such as crops or flips, while preserving the target label when that transformation is valid. It can improve robustness to expected variation, but invalid transformations can change the label or distort the task.",
            ("Transformations should preserve labels.", "Augmentation adds training variation.", "Validate transformations for the domain."),
            "Give only transformations that make sense for the data and label.",
        ),
    ),
    "deep learning": (
        KnowledgeCard(
            "dl:gradient-descent",
            "What happens during gradient descent when training a neural network?",
            "The model calculates a loss, computes gradients that indicate how parameters affect that loss, and updates parameters in a direction intended to reduce it. The learning rate controls update size; gradients are calculated through backpropagation.",
            ("Loss measures model error for the objective.", "Backpropagation computes gradients.", "The optimizer updates parameters."),
            "Describe one training step from input to parameter update.",
        ),
        KnowledgeCard(
            "dl:activation",
            "Why do neural networks use activation functions?",
            "Activation functions introduce non-linearity between layers. Without non-linear activations, stacking linear layers is still equivalent to one linear transformation and cannot model general non-linear relationships.",
            ("Activations add non-linearity.", "A stack of linear layers remains linear.", "Different activations have different properties."),
            "Explain why depth alone is insufficient without non-linear transformations.",
        ),
        KnowledgeCard(
            "dl:epoch-batch",
            "What is the difference between an epoch and a batch?",
            "An epoch is one pass through the training dataset. A batch is a subset processed before an optimizer update. A dataset can therefore be divided into multiple batches within one epoch.",
            ("Epoch: one dataset pass.", "Batch: subset used for a training step.", "Batch size affects memory and optimization behavior."),
            "Use a dataset of a known size to show how many batches form an epoch.",
        ),
        KnowledgeCard(
            "dl:backpropagation",
            "What is backpropagation used for?",
            "Backpropagation applies the chain rule to calculate how the loss changes with each network parameter. An optimizer then uses those gradients to update parameters. Backpropagation computes gradients; it is not itself the update rule.",
            ("Uses the chain rule.", "Computes loss gradients for parameters.", "The optimizer applies updates."),
            "Keep gradient calculation separate from the optimizer step.",
        ),
    ),
    "reinforcement learning": (
        KnowledgeCard(
            "rl:agent-environment",
            "What are an agent, an environment, an action, and a reward in reinforcement learning?",
            "An agent observes the environment and chooses actions. The environment changes state and returns feedback, often as a reward. Learning aims to choose actions that produce high cumulative reward under the defined task.",
            ("Agent chooses actions from observations.", "Environment returns new observations and reward.", "Reward design defines what behavior is encouraged."),
            "Use the actual state, action, and reward definitions from the project if you discuss an implementation.",
        ),
        KnowledgeCard(
            "rl:policy",
            "What is a policy in reinforcement learning?",
            "A policy is a rule or function that selects an action from a state or observation. It can be deterministic or stochastic and may be learned from interaction or data. The policy's inputs and action space depend on the problem.",
            ("Maps observations or states to actions.", "May be deterministic or stochastic.", "Its definition depends on the environment."),
            "Describe the policy inputs and outputs only if the implementation specifies them.",
        ),
        KnowledgeCard(
            "rl:exploration",
            "What is the exploration-exploitation trade-off?",
            "Exploration tries actions to learn about their outcomes; exploitation chooses actions that currently appear valuable. Too little exploration can miss better actions, while too much can waste interaction. How to balance them depends on the task.",
            ("Exploration gathers information.", "Exploitation uses current knowledge.", "The balance affects learning and reward."),
            "Relate the trade-off to the task's feedback and safety constraints.",
        ),
        KnowledgeCard(
            "rl:reward",
            "Why is reward design important in reinforcement learning?",
            "The reward signal defines which outcomes the learning process is encouraged to favor. A poorly specified reward can lead to unintended behavior even when the agent maximizes it correctly. Reward design should reflect the real objective and constraints.",
            ("Reward encodes the objective.", "Proxy rewards can be gamed.", "Evaluate behavior against the actual task."),
            "Do not claim a reward function or outcome that is absent from the project description.",
        ),
    ),
    "artificial intelligence": (
        KnowledgeCard(
            "ai:ai-ml",
            "How is artificial intelligence broader than machine learning?",
            "Artificial intelligence is a broad area concerned with systems performing tasks associated with intelligent behavior. Machine learning is one approach within AI that learns patterns from data. AI systems can also use search, rules, planning, or other methods.",
            ("AI is the broader field.", "Machine learning is one approach within AI.", "Not every AI system learns from data."),
            "Give examples only when they help distinguish a broader goal from a specific method.",
        ),
        KnowledgeCard(
            "ai:search-heuristic",
            "What is a heuristic in an AI search problem?",
            "A heuristic estimates how promising a state is or how much cost remains to a goal. Search algorithms can use it to prioritize exploration. Whether it preserves optimality depends on the algorithm and properties such as admissibility.",
            ("A heuristic guides search.", "It is an estimate, not guaranteed truth.", "Optimality depends on the algorithm and heuristic properties."),
            "State what the heuristic estimates and whether any guarantee is required.",
        ),
        KnowledgeCard(
            "ai:state-space",
            "What does a state space represent in an AI problem?",
            "A state space represents possible configurations of a problem and the transitions between them. A search method explores these states to find a path or goal state. The definition of states and actions determines which solutions can be found.",
            ("States encode configurations.", "Actions define transitions.", "A useful representation makes the task explicit."),
            "Explain one state and one legal transition from the actual problem.",
        ),
    ),
}

TECHNICAL_QUESTION_BANK.update({
    "c": _bank_cards("c", (
        ("pointers", "What is a pointer in C, and how is it different from a regular variable?",
         "A pointer stores the address of another object. Dereferencing accesses the object at that address; using an invalid or uninitialized pointer can cause undefined behavior.",
         ("A pointer stores an address.", "The pointed-to object's lifetime must be respected.", "Dereference only a valid pointer."),
         "Explain the object and its lifetime before showing pointer operations.", "beginner"),
        ("allocation", "What is the difference between `malloc` and `calloc` in C?",
         "`malloc` allocates a requested number of bytes without initializing them. `calloc` allocates space for a number of elements and initializes the allocated bytes to zero. Both return `NULL` on allocation failure and require the caller to release successful allocations with `free`.",
         ("`malloc` takes a byte count.", "`calloc` takes element count and size and zero-initializes bytes.", "Check for failure and call `free` exactly as required."),
         "Mention allocation failure and ownership, not only initialization.", "intermediate"),
        ("struct-union", "How do a `struct` and a `union` differ in C?",
         "A structure gives each member its own storage, so its members can hold values at the same time. A union's members share storage, so it can represent one active member at a time; its size is sufficient for its largest member, subject to alignment.",
         ("Structure members have separate storage.", "Union members overlap storage.", "Track which union member is active."),
         "Use a union only when the program can reliably track the active member.", "advanced"),
    )),
    "c++": _bank_cards("c++", (
        ("constructors-destructors", "What do constructors and destructors do in C++?",
         "A constructor establishes an object's initial state. A destructor runs when the object's lifetime ends and releases resources the object owns. RAII ties resource lifetime to object lifetime, which supports reliable cleanup.",
         ("Constructors establish invariants.", "Destructors release owned resources.", "RAII connects resource lifetime with object lifetime."),
         "Describe who owns the resource and when cleanup occurs.", "beginner"),
        ("overloading", "What is function overloading in C++?",
         "Function overloading allows functions to share a name when their parameter lists differ. The compiler selects an overload using the call's argument types and conversions; return type alone cannot distinguish overloads.",
         ("Parameter lists distinguish overloads.", "Resolution uses argument types and conversions.", "Return type alone is insufficient."),
         "Give two overload signatures and explain how a call resolves.", "intermediate"),
        ("inheritance-polymorphism", "How does runtime polymorphism work with inheritance in C++?",
         "A base-class pointer or reference can refer to a derived object. When a function is virtual, the call can dispatch to the derived override at runtime. The base interface should have a virtual destructor when objects may be deleted through a base pointer.",
         ("Use a base interface and derived implementation.", "Virtual dispatch selects an override at runtime.", "Consider a virtual base destructor for polymorphic deletion."),
         "Distinguish compile-time overloading from runtime virtual dispatch.", "advanced"),
    )),
    "java": _bank_cards("java", (
        ("jvm-jre-jdk", "What are the JVM, JRE, and JDK?",
         "The JVM executes Java bytecode. The JRE traditionally bundles the JVM and runtime libraries needed to run applications. The JDK adds developer tools such as the compiler; modern Java distributions may package these components differently.",
         ("JVM executes bytecode.", "Runtime libraries support execution.", "JDK includes development tools."),
         "Describe their roles; note that distribution packaging can vary by Java version.", "beginner"),
        ("interface-abstract-class", "When would you use a Java interface instead of an abstract class?",
         "An interface defines a contract that unrelated classes can implement, and a class can implement multiple interfaces. An abstract class can share state and implementation through a common base class, but Java classes have only one direct superclass.",
         ("Interfaces express capabilities or contracts.", "Abstract classes can share state and implementation.", "A class can implement multiple interfaces."),
         "Choose based on whether the types share identity/state or only a capability.", "intermediate"),
        ("exception-handling", "How does exception handling work in Java?",
         "A `try` block encloses code that may fail; `catch` handles matching exception types, and `finally` can perform cleanup. Checked exceptions must be handled or declared, while unchecked exceptions do not have that compile-time requirement.",
         ("Catch specific exception types.", "Checked exceptions are handled or declared.", "`finally` is commonly used for cleanup; try-with-resources is preferred for closeable resources."),
         "Mention try-with-resources when discussing files or other closeable resources.", "advanced"),
    )),
    "javascript": _bank_cards("javascript", (
        ("declarations", "How do `let`, `const`, and `var` differ in JavaScript?",
         "`let` and `const` are block-scoped; `const` prevents reassignment of the binding but does not freeze an object. `var` is function-scoped and has older hoisting behavior, so modern code generally prefers `let` or `const`.",
         ("`let` and `const` are block-scoped.", "`const` does not make referenced objects immutable.", "`var` is function-scoped."),
         "Use a short block example and distinguish reassignment from object mutation.", "beginner"),
        ("promises-async", "How do Promises and `async`/`await` handle asynchronous work in JavaScript?",
         "A Promise represents a result that may become available later. An `async` function returns a Promise, and `await` pauses that function until the Promise settles; `try`/`catch` can handle rejection around awaited work.",
         ("Promises represent eventual completion or failure.", "`async` functions return Promises.", "Handle rejection explicitly."),
         "Explain the error path as well as the success path.", "intermediate"),
        ("event-loop", "How does the JavaScript event loop coordinate asynchronous callbacks?",
         "JavaScript runs synchronous code on its call stack. When the stack is clear, the event loop schedules queued work; Promise reactions run as microtasks, generally before the next task such as a timer callback. Exact host APIs also involve browser or runtime queues.",
         ("Synchronous work runs on the call stack.", "Promise reactions use the microtask queue.", "Host environments provide additional task sources."),
         "Trace one synchronous statement, Promise callback, and timer callback in order.", "advanced"),
    )),
    "r": _bank_cards("r", (
        ("vectors", "What is a vector in R, and why is vectorization useful?",
         "A vector is a one-dimensional collection whose elements share a type. Many R operations work on whole vectors, which can make code concise and lets optimized implementations perform elementwise work without an explicit R-level loop.",
         ("Atomic vectors have a common underlying type.", "Operations can be elementwise.", "Vectorization improves expressiveness; performance depends on the operation."),
         "Show a vector operation and state its resulting values.", "beginner"),
        ("data-frame-tibble", "How is a data frame organized in R?",
         "A data frame is a tabular list of columns with equal row counts; columns can have different types. A tibble is a modern data-frame variant with some friendlier printing and subsetting behavior.",
         ("Rows represent observations.", "Columns may have different types.", "A tibble is a data-frame variant."),
         "Describe the dimensions and types of a small example table.", "intermediate"),
        ("missing-values", "How should missing values be handled in an R analysis?",
         "R represents missing values with `NA`. Identify where and why values are missing, then choose a task-appropriate strategy such as explicit exclusion, imputation, or a method that handles missingness. The choice should be documented and checked for bias.",
         ("Detect `NA` values explicitly.", "Understand the missingness and task.", "Document and validate the chosen treatment."),
         "Do not replace missing values mechanically without checking their meaning.", "advanced"),
    )),
    "operating systems": _bank_cards("operating-systems", (
        ("process-thread", "What is the difference between a process and a thread?",
         "A process is an executing program with its own address space and resources. Threads are execution paths within a process and typically share that process's memory, while each thread has its own execution state.",
         ("Processes have separate address spaces.", "Threads in a process share resources.", "Shared memory requires coordination."),
         "Compare isolation and communication costs for the actual workload.", "beginner"),
        ("deadlock", "What conditions can lead to deadlock in an operating system?",
         "Deadlock requires mutual exclusion, hold-and-wait, no preemption, and circular wait. Preventing or breaking at least one condition can avoid deadlock; detection and recovery are other strategies.",
         ("Name the four Coffman conditions.", "Prevention breaks at least one condition.", "Detection/recovery is an alternative strategy."),
         "Use a two-resource, two-process example to illustrate circular wait.", "intermediate"),
        ("virtual-memory", "How does virtual memory allow a process to use an address space larger than physical RAM?",
         "Virtual addresses are translated to physical memory, commonly through page tables and hardware translation support. Pages not currently resident may be backed by storage and loaded on demand, but excessive paging can cause major performance costs.",
         ("Virtual and physical addresses differ.", "Paging maps memory in fixed-size units.", "Heavy page faults can cause thrashing."),
         "Explain the translation path and distinguish address-space size from available RAM.", "advanced"),
    )),
    "computer networks": _bank_cards("computer-networks", (
        ("tcp-udp", "How do TCP and UDP differ?",
         "TCP provides a reliable, ordered byte stream with connection management and retransmission. UDP sends independent datagrams without those delivery guarantees, giving applications more control over reliability and timing.",
         ("TCP is ordered and retransmits lost data.", "UDP does not guarantee delivery or order.", "Choose based on application requirements."),
         "Relate the choice to latency, loss tolerance, and application-level recovery.", "beginner"),
        ("dns-http", "What roles do DNS and HTTP play when a browser opens a website?",
         "DNS resolves a domain name to network records such as an IP address. HTTP defines request and response messages between a client and server; HTTPS protects that exchange with TLS.",
         ("DNS resolves names.", "HTTP defines application messages.", "HTTPS uses TLS to protect the connection."),
         "Trace name resolution separately from the later HTTP exchange.", "intermediate"),
        ("subnet-routing", "What is the purpose of an IP subnet mask?",
         "A subnet mask identifies which bits of an IP address represent the network prefix and which identify a host within it. Routers use the prefix to make forwarding decisions; subnet size depends on the prefix length.",
         ("A prefix identifies the network portion.", "Prefix length determines subnet size.", "Routing decisions use network prefixes."),
         "Work through a small prefix example rather than memorizing a mask.", "advanced"),
    )),
    "database management systems": _bank_cards("dbms", (
        ("normalization", "What problem does database normalization address?",
         "Normalization organizes related data to reduce avoidable duplication and update anomalies. The appropriate schema depends on functional dependencies and workload; normalization is not a substitute for understanding query needs.",
         ("Reduces redundancy and anomalies.", "Functional dependencies guide decomposition.", "Consider workload without abandoning consistency."),
         "Explain one insert, update, or delete anomaly the schema avoids.", "beginner"),
        ("transactions", "What are the ACID properties of a database transaction?",
         "Atomicity treats a transaction as a unit, consistency preserves constraints, isolation controls interactions between concurrent transactions, and durability preserves committed results according to the system's guarantees.",
         ("Atomicity: all-or-nothing.", "Consistency: valid state transitions.", "Isolation and durability cover concurrency and persistence."),
         "Use a concrete multi-step update to explain each property.", "intermediate"),
        ("indexing", "How do database indexes affect read and write performance?",
         "An index can reduce the rows examined for a query, but it consumes storage and must be maintained during writes. The best index depends on query predicates, data distribution, and the query plan.",
         ("Indexes can accelerate selective reads.", "Writes maintain index structures.", "Validate with representative query plans."),
         "Discuss the workload and query plan instead of suggesting an index on every column.", "advanced"),
    )),
    "numpy": _bank_cards("numpy", (
        ("ndarray", "What is a NumPy `ndarray`?",
         "An `ndarray` is a multidimensional array whose elements have a common data type. It stores shape and stride metadata and supports vectorized operations over its elements.",
         ("A NumPy array has a shape and dtype.", "It can have multiple dimensions.", "Operations can work over whole arrays."),
         "Give the shape and dtype of a small example array.", "beginner"),
        ("broadcasting", "What is broadcasting in NumPy?",
         "Broadcasting lets NumPy apply elementwise operations to arrays with compatible shapes without explicitly copying values to equal-sized arrays. Dimensions are compatible when they are equal or one of them is 1, comparing from the trailing dimensions.",
         ("Compare dimensions from the right.", "Equal dimensions or size 1 are compatible.", "Incompatible shapes raise an error."),
         "Write out the aligned shapes before predicting the result.", "intermediate"),
        ("views-copies", "How can NumPy views and copies affect array mutation?",
         "A view shares underlying data with another array, while a copy owns separate data. Mutating a view can therefore change the original array; whether slicing returns a view or copy depends on the operation.",
         ("Views share storage.", "Copies are independent.", "Check the operation before assuming mutation behavior."),
         "Use `shares_memory` or an explicit copy when ownership matters.", "advanced"),
    )),
    "pandas": _bank_cards("pandas", (
        ("series-dataframe", "What is the difference between a Pandas Series and DataFrame?",
         "A Series is a one-dimensional labeled array. A DataFrame is a two-dimensional labeled table made of aligned columns, which are commonly Series objects.",
         ("Series is one-dimensional.", "DataFrame is tabular with labeled rows and columns.", "Indexes align data during many operations."),
         "Describe the index and columns in a small example.", "beginner"),
        ("missing-values", "How can you inspect and handle missing values in Pandas?",
         "Use methods such as `isna` to locate missing values and summarize their distribution. Depending on the data and analysis, you can drop rows/columns or fill values, but the choice should preserve meaning and avoid leakage from validation/test data.",
         ("Inspect missingness before changing data.", "Choose drop or imputation based on context.", "Fit learned imputation only on training data."),
         "Explain why the selected treatment is appropriate for the dataset.", "intermediate"),
        ("groupby-merge", "How do `groupby` and `merge` support tabular analysis in Pandas?",
         "`groupby` splits rows into groups and applies aggregation or transformation. `merge` combines tables using key columns, with join type controlling which rows are retained; check key uniqueness to avoid unexpected row multiplication.",
         ("Group and aggregate by keys.", "Merge using explicit join keys and type.", "Check cardinality and duplicate keys."),
         "State the expected row count before and after the operation.", "advanced"),
    )),
    "matplotlib": _bank_cards("matplotlib", (
        ("figure-axes", "What are a Figure and an Axes in Matplotlib?",
         "A Figure is the overall drawing canvas, and an Axes is an individual plotting area within it. A Figure can contain multiple Axes, each with its own data, scales, and labels.",
         ("Figure contains the overall layout.", "Axes contains a plot.", "Multiple Axes can share a Figure."),
         "Use the object-oriented API when creating multiple plots.", "beginner"),
        ("plot-selection", "How do you choose an appropriate Matplotlib plot type?",
         "Choose a plot based on the variables and comparison: line plots show ordered trends, scatter plots show relationships, and bars compare categories. Labels and units help prevent misleading interpretation.",
         ("Match plot type to variable types.", "Show units and labels.", "Avoid implying continuity or scale that the data does not support."),
         "Explain what a reader should compare before choosing the chart.", "intermediate"),
        ("layout-backend", "How can you make a multi-panel Matplotlib figure readable?",
         "Create separate Axes for distinct comparisons, share scales only when meaningful, label each panel, and use layout tools such as constrained layout to reduce overlap. Check the rendered output at its intended size.",
         ("Use separate, clearly titled Axes.", "Share scales only when comparisons justify it.", "Inspect final rendering for overlap."),
         "Describe the figure at its display size, not only in code.", "advanced"),
    )),
    "scikit-learn": _bank_cards("scikit-learn", (
        ("estimator-api", "What do `fit`, `predict`, and `transform` mean in scikit-learn?",
         "`fit` learns model or transformer state from data. `predict` produces estimates from a fitted predictor, while `transform` changes data using a fitted transformer. `fit_transform` is a convenience for training data when supported.",
         ("Fit learns state.", "Predict estimates targets.", "Transform applies a learned data transformation."),
         "Keep training and inference operations distinct.", "beginner"),
        ("pipeline", "Why use a scikit-learn Pipeline?",
         "A Pipeline chains preprocessing and an estimator so the same transformations are applied consistently. It also lets cross-validation fit preprocessing inside each training fold, helping avoid data leakage.",
         ("Chains transformations and estimator.", "Keeps train/inference steps consistent.", "Prevents preprocessing leakage during cross-validation."),
         "Explain which steps are fitted and where cross-validation occurs.", "intermediate"),
        ("evaluation", "How should you choose a metric for a scikit-learn classifier?",
         "Choose a metric based on the task and error costs. Accuracy may hide poor minority-class performance; precision, recall, F1, or ROC/precision-recall measures answer different questions. Select thresholds and metrics using validation data, not the held-out test set.",
         ("Relate metrics to error costs.", "Consider class imbalance.", "Reserve test data for final evaluation."),
         "State the application cost of false positives and false negatives.", "advanced"),
    )),
    "tensorflow": _bank_cards("tensorflow", (
        ("tensor", "What is a TensorFlow tensor?",
         "A tensor is a multidimensional value with a shape and data type. TensorFlow operations consume and produce tensors, which may be placed on supported execution devices.",
         ("Tensor has rank, shape, and dtype.", "Operations transform tensors.", "Shape compatibility matters."),
         "Explain the input and output shapes in a simple operation.", "beginner"),
        ("gradient-tape", "What does `GradientTape` do in TensorFlow?",
         "`GradientTape` records operations on watched tensors so TensorFlow can calculate derivatives with automatic differentiation. Those gradients can then be applied by an optimizer to update trainable variables.",
         ("Records differentiable operations.", "Computes gradients with respect to selected variables.", "An optimizer applies the updates."),
         "Distinguish gradient calculation from parameter updates.", "intermediate"),
        ("tf-data", "Why use `tf.data` for an input pipeline?",
         "`tf.data` composes dataset transformations such as mapping, batching, and prefetching. A well-designed pipeline can overlap input preparation with model execution, but its performance should be measured and its transformations must preserve labels and ordering requirements.",
         ("Compose input transformations.", "Batch and prefetch when appropriate.", "Validate semantics and measure throughput."),
         "Check shuffling, batching, and repeat behavior against the training objective.", "advanced"),
    )),
    "pytorch": _bank_cards("pytorch", (
        ("tensor-autograd", "How does PyTorch autograd calculate gradients?",
         "Operations on tensors with gradient tracking build a computation graph. Calling `backward` propagates derivatives through that graph and accumulates gradients in leaf tensors' `.grad` fields.",
         ("Tracked operations form a graph.", "`backward` computes derivatives.", "Gradients accumulate until cleared."),
         "Mention when gradients must be reset between optimizer steps.", "beginner"),
        ("dataset-dataloader", "What roles do `Dataset` and `DataLoader` play in PyTorch?",
         "A Dataset defines how to access individual examples. A DataLoader batches and iterates over those examples and can support shuffling and parallel loading.",
         ("Dataset supplies examples.", "DataLoader batches and iterates.", "Shuffling and worker choices depend on the task."),
         "Explain how one batch is produced from the Dataset.", "intermediate"),
        ("training-loop", "What are the main steps in a PyTorch training iteration?",
         "A typical iteration clears old gradients, runs a forward pass, computes loss, calls backward to calculate gradients, and asks the optimizer to update parameters. Evaluation mode and gradient disabling are used separately for inference or validation.",
         ("Clear gradients before the new step.", "Forward pass, loss, backward, optimizer update.", "Use evaluation mode appropriately."),
         "Explain why training and evaluation modes are not interchangeable.", "advanced"),
    )),
    "opencv": _bank_cards("opencv", (
        ("image-array", "How does OpenCV represent a color image loaded with `imread`?",
         "OpenCV commonly represents an image as a NumPy array with height, width, and channel dimensions. Color images are conventionally stored in BGR channel order, unlike many libraries that use RGB.",
         ("Image data is an array.", "Check shape and dtype.", "OpenCV color order is commonly BGR."),
         "Verify channel order before displaying or passing an image to another library.", "beginner"),
        ("resize", "What should you consider when resizing an image with OpenCV?",
         "Resizing changes the spatial dimensions and uses interpolation to estimate new pixel values. Choose interpolation based on whether the image is enlarged or reduced, and update any associated boxes or masks consistently.",
         ("Interpolation affects resampled pixels.", "Downscaling and upscaling may use different methods.", "Transform labels and coordinates consistently."),
         "Explain how the resize affects both image content and annotations.", "intermediate"),
        ("threshold-contours", "When might thresholding and contours be used in OpenCV?",
         "Thresholding converts image intensities into a binary mask according to a rule. Contour detection can then trace boundaries in that mask. The approach depends on lighting, noise, and whether the object separates from its background.",
         ("Threshold creates a binary image.", "Contours trace boundaries.", "Noise and illumination affect results."),
         "Describe preprocessing and failure cases rather than assuming a clean mask.", "advanced"),
    )),
    "flask": _bank_cards("flask", (
        ("routing", "How does routing work in Flask?",
         "A Flask route associates a URL rule and HTTP methods with a view function. The function can read request data and return a response; route parameters can capture parts of the URL.",
         ("Routes map URLs to view functions.", "Declare supported HTTP methods.", "Return an appropriate response."),
         "Mention input validation and status codes for API routes.", "beginner"),
        ("request-context", "What is the difference between Flask's request and application contexts?",
         "The request context provides request-specific objects such as `request`, while the application context provides application-scoped objects such as `current_app`. Flask pushes and pops these contexts around request handling and certain CLI operations.",
         ("Request context is per request.", "Application context exposes the active app.", "Context-local proxies are only valid while a context is active."),
         "Explain why a context error can occur outside a request or CLI context.", "intermediate"),
        ("extensions-factory", "Why might a Flask application use an application factory?",
         "An application factory creates and configures an app instance through a function. It supports multiple configurations in tests and production and helps initialize extensions without binding them to a single global app.",
         ("Create app instances with configuration.", "Initialize extensions with the created app.", "Supports isolated tests and multiple environments."),
         "Explain how the factory avoids global state in the project.", "advanced"),
    )),
    "fastapi": _bank_cards("fastapi", (
        ("validation", "How does FastAPI validate request data?",
         "FastAPI uses declared parameter and Pydantic model types to parse and validate incoming data. Invalid data produces a structured validation response before the route logic handles a valid model.",
         ("Declare request shape with types/models.", "Validation happens before route logic.", "Invalid input receives a validation error response."),
         "Distinguish validation from business-rule checks.", "beginner"),
        ("dependency-injection", "How does dependency injection help organize FastAPI routes?",
         "A route can declare dependencies with `Depends`, and FastAPI resolves them for the request. This centralizes reusable concerns such as database sessions or authentication and makes dependency overrides useful in tests.",
         ("Dependencies are declared per route.", "Reusable setup is shared.", "Tests can override dependencies."),
         "Keep request-scoped resource cleanup in the dependency lifecycle.", "intermediate"),
        ("async", "When should a FastAPI endpoint use `async def` rather than `def`?",
         "Use `async def` when the endpoint performs awaitable I/O and can yield control while waiting. A blocking call inside an async function still blocks its event loop; synchronous endpoints are appropriate for blocking libraries handled by the framework's thread pool.",
         ("Await non-blocking I/O.", "Blocking calls remain blocking inside async code.", "Choose based on the libraries and workload."),
         "Do not mark an endpoint async unless its call path avoids blocking the event loop.", "advanced"),
    )),
    "html": _bank_cards("html", (
        ("semantic-elements", "Why use semantic HTML elements?",
         "Semantic elements describe the role of content, such as navigation, main content, or an article. They improve document structure for assistive technology and make markup easier to understand.",
         ("Choose elements by meaning.", "Use landmarks for page structure.", "Semantics support accessibility and maintainability."),
         "Prefer a meaningful element over a generic container when one fits.", "beginner"),
        ("forms-labels", "How should an HTML form label be associated with an input?",
         "A `label` can wrap its control or use a `for` value matching the control's `id`. This gives the control an accessible name and enlarges the clickable target.",
         ("Associate label and control explicitly or by nesting.", "Use unique IDs.", "Provide clear instructions for required input."),
         "Verify the control can be identified without relying on placeholder text.", "intermediate"),
        ("script-loading", "How do `defer` and `async` affect external scripts in HTML?",
         "`defer` downloads a classic external script in parallel and executes it after parsing, preserving document order. `async` executes as soon as downloading finishes and does not guarantee order, so it suits independent scripts.",
         ("Both can download without blocking parsing.", "`defer` preserves order and waits for parsing.", "`async` execution order is not guaranteed."),
         "Choose based on script dependencies and DOM requirements.", "advanced"),
    )),
    "css": _bank_cards("css", (
        ("box-model", "What is the CSS box model?",
         "An element's box consists of content, padding, border, and margin. With `content-box`, declared width applies to content; `border-box` includes padding and border in the declared dimensions.",
         ("Content, padding, border, and margin are distinct.", "`box-sizing` changes width calculation.", "Margins are outside the border."),
         "Use `box-sizing: border-box` when predictable component sizing is useful.", "beginner"),
        ("specificity", "How does CSS specificity affect which rule is applied?",
         "When declarations conflict, the cascade considers origin and importance, cascade layer, specificity, and source order. IDs generally outweigh classes, which outweigh element selectors; source order resolves otherwise equal rules.",
         ("Specificity compares selector weight.", "The cascade has factors beyond specificity.", "Source order resolves equal-priority declarations."),
         "Inspect the full cascade rather than adding selectors blindly.", "intermediate"),
        ("flex-grid", "When would you choose CSS Grid over Flexbox?",
         "Flexbox is suited to arranging items along one primary axis, while Grid manages rows and columns together. They can be combined; choose based on whether the layout is primarily one-dimensional or two-dimensional.",
         ("Flexbox is primarily one-dimensional.", "Grid controls rows and columns.", "Use the simplest layout model that expresses the design."),
         "Describe the layout constraints before selecting the model.", "advanced"),
    )),
    "git": _bank_cards("git", (
        ("working-index-commit", "What is the difference between the working tree, staging area, and a Git commit?",
         "The working tree contains current files, the staging area records the next snapshot, and a commit stores that snapshot with metadata in repository history. Staging lets you choose which changes belong together.",
         ("Working tree is editable content.", "Index/staging area prepares a snapshot.", "Commit records a snapshot in history."),
         "Use `git status` to inspect each area's changes.", "beginner"),
        ("merge-rebase", "How do merge and rebase differ in Git?",
         "Merge combines histories and may create a merge commit, preserving branch topology. Rebase replays commits onto a new base, producing new commit IDs and a linear history; avoid rewriting commits that others already depend on.",
         ("Merge preserves existing commit identities.", "Rebase replays and changes commit IDs.", "Coordinate before rewriting shared history."),
         "Choose based on collaboration policy and whether history is shared.", "intermediate"),
        ("reset-revert", "When should you use `git revert` instead of `git reset`?",
         "`git revert` creates a new commit that reverses earlier changes, which is suitable for shared history. `git reset` moves a branch reference and may alter the index or working tree, so it is generally used to revise local history carefully.",
         ("Revert is history-preserving.", "Reset moves a reference and can change local state.", "Shared history should not be rewritten casually."),
         "Check whether the commit has been shared before choosing a history operation.", "advanced"),
    )),
    "github": _bank_cards("github", (
        ("remote-repository", "How is a GitHub repository related to a local Git repository?",
         "A GitHub repository is a hosted remote that stores Git commits and collaboration data. A local Git repository contains its own history; pushing sends commits to the remote and fetching retrieves remote references.",
         ("Git is the version-control system.", "GitHub hosts repositories and collaboration features.", "Push and fetch synchronize commit history."),
         "Distinguish a local commit from one already pushed to a remote.", "beginner"),
        ("pull-request", "What is a pull request used for on GitHub?",
         "A pull request proposes changes from one branch or fork for review and discussion before integration. It can run checks, collect feedback, and show the difference from the target branch.",
         ("Proposes changes for integration.", "Supports review and discussion.", "Automated checks can validate changes."),
         "Keep the change focused and explain how it was tested.", "intermediate"),
        ("actions", "How can GitHub Actions help validate a software change?",
         "A GitHub Actions workflow runs jobs in response to configured events. Jobs can install dependencies, run tests or linters, and report status; secrets and permissions should be scoped to what the workflow needs.",
         ("Workflows respond to events.", "Jobs run repeatable checks.", "Scope permissions and secrets narrowly."),
         "Make checks reproducible and avoid granting workflows unnecessary write access.", "advanced"),
    )),
})

SKILL_BANK_KEYS = {
    "python": "python",
    "machine learning": "machine learning",
    "sql": "sql",
    "data structures": "data structures",
    "algorithms": "algorithms",
    "object-oriented programming": "object-oriented programming",
    "natural language processing": "natural language processing",
    "computer vision": "computer vision",
    "deep learning": "deep learning",
    "reinforcement learning": "reinforcement learning",
    "artificial intelligence": "artificial intelligence",
    "c": "c",
    "c++": "c++",
    "java": "java",
    "javascript": "javascript",
    "r": "r",
    "operating systems": "operating systems",
    "computer networks": "computer networks",
    "database management systems": "database management systems",
    "numpy": "numpy",
    "pandas": "pandas",
    "matplotlib": "matplotlib",
    "scikit-learn": "scikit-learn",
    "tensorflow": "tensorflow",
    "pytorch": "pytorch",
    "opencv": "opencv",
    "flask": "flask",
    "fastapi": "fastapi",
    "html": "html",
    "css": "css",
    "git": "git",
    "github": "github",
}

TECHNICAL_TOPIC_GROUPS = {
    "python": "programming:python",
    "c": "programming:c-family",
    "c++": "programming:c-family",
    "java": "programming:java",
    "javascript": "programming:javascript",
    "r": "programming:r",
    "data structures": "core:data-structures-algorithms",
    "algorithms": "core:data-structures-algorithms",
    "object-oriented programming": "core:object-oriented-programming",
    "operating systems": "core:operating-systems",
    "computer networks": "core:computer-networks",
    "database management systems": "data:sql-dbms",
    "sql": "data:sql-dbms",
    "machine learning": "ai:machine-learning",
    "deep learning": "ai:deep-learning",
    "reinforcement learning": "ai:reinforcement-learning",
    "artificial intelligence": "ai:artificial-intelligence",
    "natural language processing": "ai:natural-language-processing",
    "computer vision": "ai:computer-vision",
    "opencv": "ai:computer-vision",
    "numpy": "library:data-science",
    "pandas": "library:data-science",
    "matplotlib": "library:data-science",
    "scikit-learn": "library:data-science",
    "tensorflow": "library:deep-learning-frameworks",
    "pytorch": "library:deep-learning-frameworks",
    "flask": "web:api-frameworks",
    "fastapi": "web:api-frameworks",
    "html": "web:fundamentals",
    "css": "web:fundamentals",
    "git": "tools:version-control",
    "github": "tools:version-control",
}

TECHNICAL_TOPIC_LABELS = {
    "programming:python": "Programming · Python",
    "programming:c-family": "Programming · C and C++",
    "programming:java": "Programming · Java",
    "programming:javascript": "Programming · JavaScript",
    "programming:r": "Programming · R",
    "core:data-structures-algorithms": "Computer Science · Data Structures and Algorithms",
    "core:object-oriented-programming": "Computer Science · Object-Oriented Programming",
    "core:operating-systems": "Computer Science · Operating Systems",
    "core:computer-networks": "Computer Science · Computer Networks",
    "data:sql-dbms": "Data · SQL and DBMS",
    "ai:machine-learning": "AI · Machine Learning",
    "ai:deep-learning": "AI · Deep Learning",
    "ai:reinforcement-learning": "AI · Reinforcement Learning",
    "ai:artificial-intelligence": "AI · Artificial Intelligence",
    "ai:natural-language-processing": "AI · NLP",
    "ai:computer-vision": "AI · Computer Vision",
    "library:data-science": "Libraries · Data Science",
    "library:deep-learning-frameworks": "Libraries · Deep Learning",
    "web:api-frameworks": "Web · API Frameworks",
    "web:fundamentals": "Web · HTML and CSS",
    "tools:version-control": "Tools · Git and GitHub",
}

DIFFICULTY_OVERRIDES = {
    "python:list-tuple": "beginner",
    "python:mutable-immutable": "beginner",
    "python:decorators": "intermediate",
    "python:exceptions": "beginner",
    "python:copy": "advanced",
    "python:dictionary": "intermediate",
    "python:generators": "intermediate",
    "python:comprehensions": "beginner",
    "python:identity-equality": "beginner",
    "python:context-manager": "intermediate",
    "ml:supervised-unsupervised": "beginner",
    "ml:overfitting": "intermediate",
    "ml:bias-variance": "advanced",
    "ml:classification-regression": "beginner",
    "ml:decision-tree": "intermediate",
    "ml:data-splits": "intermediate",
    "ml:data-leakage": "advanced",
    "ml:cross-validation": "advanced",
    "ml:precision-recall": "intermediate",
    "ml:feature-scaling": "advanced",
    "sql:primary-foreign-keys": "beginner",
    "sql:where-having": "beginner",
    "sql:joins": "beginner",
    "sql:group-by": "intermediate",
    "sql:index": "intermediate",
    "sql:null": "beginner",
    "sql:transactions": "advanced",
    "sql:subquery": "advanced",
    "ds:array-linked-list": "beginner",
    "ds:stack-queue": "beginner",
    "ds:hash-map": "intermediate",
    "complexity:big-o": "beginner",
    "complexity:binary-search": "intermediate",
    "ds:set": "beginner",
    "ds:tree-heap": "advanced",
    "algorithm:recursion": "beginner",
    "algorithm:sorting": "intermediate",
    "algorithm:recursion-iteration": "advanced",
    "nlp:tokenization": "beginner",
    "nlp:stemming-lemmatization": "intermediate",
    "nlp:embeddings": "advanced",
    "nlp:precision-recall": "intermediate",
    "cv:classification-detection-segmentation": "beginner",
    "cv:convolution": "intermediate",
    "cv:augmentation": "advanced",
    "dl:gradient-descent": "intermediate",
    "dl:activation": "beginner",
    "dl:epoch-batch": "beginner",
    "dl:backpropagation": "advanced",
    "rl:agent-environment": "beginner",
    "rl:policy": "intermediate",
    "rl:exploration": "advanced",
    "rl:reward": "advanced",
    "ai:ai-ml": "beginner",
    "ai:search-heuristic": "intermediate",
    "ai:state-space": "advanced",
    "oop:encapsulation": "beginner",
    "oop:inheritance-composition": "intermediate",
    "oop:polymorphism": "intermediate",
    "oop:solid": "advanced",
}

for _bank_name, _cards in TECHNICAL_QUESTION_BANK.items():
    TECHNICAL_QUESTION_BANK[_bank_name] = tuple(
        replace(card, difficulty=DIFFICULTY_OVERRIDES.get(card.concept, card.difficulty))
        for card in _cards
    )

PROJECT_METHODS = (
    ProjectMethod(
        "project:multi-agent",
        ("multi-agent system", "multi agent system", "multi-agent", "multi agent"),
        "Why did {project} use a multi-agent approach?",
        "A multi-agent system models multiple agents that can act within a shared environment. The resume mentions this approach but does not state the agent roles, communication design, or selection rationale. [Explain the actual design and why it was chosen.]",
        ("State each agent's role.", "Describe communication or coordination only if implemented.", "Explain the reason for this architecture."),
        "Be specific about coordination rules; do not imply capabilities the implementation did not include.",
    ),
    ProjectMethod(
        "project:reinforcement-learning",
        ("reinforcement learning",),
        "What role does reinforcement learning play in {project}?",
        "Reinforcement learning trains an agent to choose actions using feedback such as rewards. The resume mentions reinforcement learning but does not specify the state, action, reward, or evaluation design. [Describe only the components that were actually implemented.]",
        ("An agent observes and acts.", "Rewards provide feedback.", "Project-specific state and reward details need to come from your implementation."),
        "Explain the actual state, action, and reward definitions if you used them.",
    ),
    ProjectMethod(
        "project:wireless-sensor-network",
        ("wireless sensor network", "wireless sensor networks", "wsn"),
        "What is a wireless sensor network, and what does {project} study?",
        "A wireless sensor network consists of distributed sensor nodes that communicate wirelessly to collect or relay data. The resume names this domain but does not state the network's exact objective. [Describe the actual sensing task and constraints.]",
        ("Nodes sense or relay data.", "Wireless communication has resource constraints.", "The project's objective must be stated from its own description."),
        "Name the nodes, communication assumptions, and objective only when they are documented.",
    ),
    ProjectMethod(
        "project:cluster-head",
        ("cluster-head selection", "cluster head selection", "cluster-head", "cluster head"),
        "What is cluster-head selection in {project}?",
        "Cluster-head selection chooses a node to coordinate a group, often aggregating or forwarding data. The resume mentions cluster-head selection but does not identify its selection criteria or algorithm. [Describe the criteria your implementation used.]",
        ("A cluster head coordinates a group of nodes.", "It may aggregate or forward data.", "Selection criteria vary by method."),
        "Do not name an optimization algorithm unless it appears in the implementation.",
    ),
    ProjectMethod(
        "project:energy-efficiency",
        ("energy efficiency", "energy-efficient", "energy efficient"),
        "Why is energy efficiency important in {project}?",
        "Sensor nodes may have limited energy, so reducing unnecessary sensing, communication, or computation can extend useful operation. The resume mentions energy efficiency but does not specify which trade-offs the project measured. [Describe the actual energy objective and evidence.]",
        ("Communication and computation consume resources.", "Energy objectives involve trade-offs.", "Project-specific measurements must be verified."),
        "Explain what was measured; do not claim a lifetime improvement without evidence.",
    ),
    ProjectMethod(
        "project:optimal-routing",
        ("optimal path routing", "optimal routing", "path routing"),
        "What does optimal-path routing mean in {project}?",
        "Routing selects a path for data through a network according to an objective and constraints. The resume mentions path routing but does not state the optimization objective, constraints, or algorithm. [Name those only if your implementation defines them.]",
        ("A route is a sequence of network links or nodes.", "Optimality depends on the chosen objective.", "Constraints and algorithm details are project-specific."),
        "State what 'optimal' means in the implementation, such as the exact objective—not just the label.",
    ),
    ProjectMethod(
        "project:genetic-algorithm",
        ("genetic algorithm", "genetic algorithms"),
        "How does the genetic algorithm mentioned in {project} search for a solution?",
        "A genetic algorithm maintains candidate solutions and iteratively applies selection and variation operators, commonly crossover and mutation. Fitness evaluates candidates against an objective. Its effectiveness depends on representation, operators, and parameter choices.",
        ("Candidate solutions form a population.", "Selection and variation create new candidates.", "Fitness reflects the chosen objective."),
        "Tie the representation and fitness function to the actual project if you used this method.",
    ),
    ProjectMethod(
        "project:particle-swarm",
        ("particle swarm optimization", "particle swarm"),
        "What is the role of particle swarm optimization in {project}?",
        "Particle swarm optimization moves a population of candidate solutions through a search space using information about each particle's best-known position and the swarm's best-known position. The objective function evaluates candidate quality.",
        ("Particles represent candidate solutions.", "Movement uses personal and swarm bests.", "The objective function defines quality."),
        "Explain the decision variables and objective from your project only if they are documented.",
    ),
    ProjectMethod(
        "project:dijkstra",
        ("dijkstra",),
        "How does Dijkstra's algorithm support routing in {project}?",
        "Dijkstra's algorithm repeatedly selects the unvisited node with the smallest known distance and relaxes its outgoing edges. With non-negative edge weights it finds shortest-path distances from a source. Negative edge weights require another method.",
        ("It maintains tentative distances.", "It relaxes edges from the selected node.", "Edge weights must be non-negative."),
        "State the graph's edge-weight meaning and the non-negative-weight condition.",
    ),
    ProjectMethod(
        "project:k-means",
        ("k-means", "k means"),
        "How does k-means clustering assign observations in {project}?",
        "K-means alternates between assigning each observation to a nearest centroid and updating each centroid to the mean of its assigned observations. It seeks compact clusters under a distance measure and can depend on initialization and the selected value of k.",
        ("Assign points to a nearest centroid.", "Recalculate centroids as means.", "Initialization and k affect the result."),
        "Describe how k was chosen only if the project specifies that process.",
    ),
    ProjectMethod(
        "project:a-star",
        ("a* search", "a-star", "astar"),
        "How does A* search use a heuristic in {project}?",
        "A* prioritizes nodes using the cost already incurred plus a heuristic estimate of the remaining cost. With suitable conditions, including an admissible heuristic for the standard optimality guarantee, it can find a least-cost path.",
        ("Priority combines cost so far and estimated remaining cost.", "Heuristic quality affects exploration.", "Optimality depends on conditions such as admissibility."),
        "Define what the path cost and heuristic mean in the project.",
    ),
)

SECTION_HEADINGS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("professional_summary", ("professional summary", "summary", "profile", "career objective")),
    ("technical_skills", ("technical skills", "skills", "technologies", "tech stack", "technical stack", "programming languages", "tools")),
    ("education", ("education", "academic background", "academics")),
    ("experience_training", ("experience and training", "experience & training", "work experience", "professional experience", "industrial training", "internship experience", "internships", "internship", "training experience", "training", "experience", "employment history", "employment", "work history")),
    ("certifications", ("certifications", "certificates", "licenses", "licences")),
    ("projects", ("selected projects", "academic projects", "research projects", "projects", "project")),
)
OTHER_SECTION_HEADINGS = {
    "awards",
    "publications",
    "volunteering",
    "volunteer experience",
    "languages",
    "interests",
    "references",
}
BULLET_PREFIX = re.compile(r"^\s*(?:(?:[-*•▪·]+)|(?:\d+[.)]))\s*")
ACTION_VERB = re.compile(
    r"^(?:built|developed|designed|implemented|created|worked|used|utilized|"
    r"analysed|analyzed|trained|achieved|proposed|conducted|studied|performed|"
    r"deployed|tested|evaluated|implemented|contributed|led|managed|supported)\b",
    re.IGNORECASE,
)
FIELD_LABEL = re.compile(r"^(?:problem|objective|goal|aim|purpose|contribution|"
                         r"role|technology|technologies|tech stack|tools|"
                         r"method|methodology|result|outcome|impact)\s*:",
                         re.IGNORECASE)
QUESTION_WORDS = {
    "a", "an", "and", "are", "does", "for", "how", "in", "is", "it",
    "of", "the", "this", "to", "what", "when", "which", "why", "with",
}


def _clean_snippet(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    snippet = re.sub(r"\s+", " ", value).strip()
    snippet = BULLET_PREFIX.sub("", snippet).strip()
    if (
        not snippet
        or not any(character.isalnum() for character in snippet)
        or snippet.casefold() in {"null", "none", "undefined"}
    ):
        return ""
    return snippet


def _unique_snippets(values: Any) -> list[str]:
    if not isinstance(values, (list, tuple)):
        return []
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        snippet = _clean_snippet(value)
        normalized = snippet.casefold()
        if snippet and normalized not in seen:
            seen.add(normalized)
            result.append(snippet)
    return result


def _normalise_heading(line: str) -> tuple[str | None, str]:
    cleaned = re.sub(r"^\s*(?:#{1,6}\s*)?", "", line).strip()
    cleaned = re.sub(r"^\s*[-*•▪]+\s*", "", cleaned).strip()
    for section, aliases in SECTION_HEADINGS:
        for alias in aliases:
            match = re.fullmatch(
                rf"{re.escape(alias)}(?:\s*[:\-–—]\s*(.*))?",
                cleaned,
                re.IGNORECASE,
            )
            if match:
                return section, (match.group(1) or "").strip()
    if cleaned.casefold() in OTHER_SECTION_HEADINGS:
        return "other", ""
    return None, ""


def _parse_resume_sections(resume_text: str) -> dict[str, list[str]]:
    sections = {name: [] for name, _ in SECTION_HEADINGS}
    current: str | None = None
    for raw_line in resume_text.splitlines():
        section, inline_content = _normalise_heading(raw_line)
        if section:
            current = None if section == "other" else section
            if current and inline_content:
                content = _clean_snippet(inline_content)
                if content:
                    sections[current].append(content)
            continue
        if current:
            if not raw_line.strip():
                sections[current].append("")
                continue
            cleaned = _clean_snippet(raw_line)
            if cleaned:
                sections[current].append(cleaned)
    return sections


def _line_pattern(value: str) -> re.Pattern[str]:
    return re.compile(rf"(?<![A-Za-z0-9_]){re.escape(value)}(?![A-Za-z0-9_])", re.IGNORECASE)


def _matching_lines(lines: list[str] | tuple[str, ...], terms: list[str] | tuple[str, ...]) -> list[str]:
    patterns = [_line_pattern(term) for term in terms if isinstance(term, str) and term.strip()]
    return _unique_snippets([
        line for line in lines if any(pattern.search(line) for pattern in patterns)
    ])


def _skill_records(
    resume_text: str,
    resume_skills: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}
    for raw in resume_skills:
        if not isinstance(raw, dict):
            continue
        name = raw.get("name")
        if not isinstance(name, str) or not name.strip():
            continue
        canonical = name.strip()
        key = canonical.casefold()
        aliases = raw.get("aliases", [])
        if not isinstance(aliases, list):
            aliases = []
        record = records.setdefault(key, {"name": canonical, "aliases": []})
        record["aliases"] = list(dict.fromkeys([
            *record["aliases"],
            canonical,
            *(alias.strip() for alias in aliases if isinstance(alias, str) and alias.strip()),
        ]))

    if not records:
        for match in extract_skills(resume_text):
            records[match.name.casefold()] = {
                "name": match.name,
                "aliases": [match.name, *match.aliases],
            }

    resume_lines = [_clean_snippet(line) for line in resume_text.splitlines()]
    resume_lines = [line for line in resume_lines if line]
    for record in records.values():
        record["evidence"] = _matching_lines(resume_lines, record["aliases"])
    return records


def _job_skill_records(job_description: str | None) -> dict[str, dict[str, Any]]:
    if not job_description:
        return {}
    records: dict[str, dict[str, Any]] = {}
    lines = [_clean_snippet(line) for line in job_description.splitlines()]
    lines = [line for line in lines if line]
    for skill in extract_job_skills(job_description):
        name = str(skill["name"])
        aliases = skill.get("aliases", [])
        if not isinstance(aliases, list):
            aliases = []
        terms = [name, *(str(alias) for alias in aliases)]
        records[name.casefold()] = {
            "name": name,
            "aliases": terms,
            "evidence": _matching_lines(lines, terms),
            "priority": str(skill.get("priority", "unspecified")),
        }
    return records


def _knowledge_candidates(
    category: str,
    resume_records: dict[str, dict[str, Any]],
    job_records: dict[str, dict[str, Any]],
    difficulty: str,
    question_count: int,
) -> list[dict[str, Any]]:
    names = list(resume_records)
    if category == "job_description_based":
        names = list(job_records)
    elif category == "technical":
        names.extend(name for name in job_records if name not in resume_records)

    candidates: list[dict[str, Any]] = []
    for name in names:
        record = resume_records.get(name) or job_records.get(name)
        bank_key = SKILL_BANK_KEYS.get(name)
        if not record or not bank_key:
            continue
        in_resume = name in resume_records
        in_job = name in job_records
        job_priority = str(job_records.get(name, {}).get("priority", "unspecified"))
        selection_priority = (
            {"required": 0, "preferred": 1, "unspecified": 2}.get(job_priority, 2)
            if in_job
            else 3
        )
        topic_group = TECHNICAL_TOPIC_GROUPS.get(name, f"skill:{name}")
        topic_label = TECHNICAL_TOPIC_LABELS.get(topic_group, topic_group)
        source_lines = _unique_snippets([
            *(resume_records.get(name, {}).get("evidence", [])),
            *(job_records.get(name, {}).get("evidence", [])),
        ])
        supporting_line = max(
            source_lines,
            key=lambda line: (
                bool(ACTION_VERB.match(line)),
                len(line) <= 500,
                min(len(line), 500),
            ),
            default="",
        )
        bank = TECHNICAL_QUESTION_BANK[bank_key]
        level_cards = tuple(card for card in bank if card.difficulty == difficulty)
        if level_cards:
            bank = level_cards
        for question_order, card in enumerate(bank):
            evidence = [supporting_line] if supporting_line else []
            answer = card.answer
            points = list(card.important_points)
            tip = card.interview_tip
            if in_job and not in_resume:
                answer += (
                    f" The selected job description lists {record['name']}, but the "
                    "skill was not detected in the extracted resume skills. This "
                    "is knowledge preparation, not evidence of hands-on experience. "
                    "[Describe your actual exposure honestly.]"
                )
                points.append("Separate understanding of the concept from practical experience.")
                tip = "Be transparent if the resume does not document practical use of this skill."
            candidates.append({
                "category": category,
                "question": card.question,
                "sample_answer": answer,
                "simple_answer": answer,
                "important_points": list(dict.fromkeys(points)),
                "interview_tip": tip,
                "knowledge_basis": (
                    "resume_and_job_evidence"
                    if in_resume and in_job
                    else "resume_evidence"
                    if in_resume
                    else "job_requirement"
                    if in_job
                    else "general_technical_knowledge"
                ),
                "evidence": evidence,
                "dedupe_key": card.concept,
                "skill_name": record["name"],
                "topic_group": topic_label,
                "difficulty_level": card.difficulty,
                "job_skill_priority": job_priority if in_job else None,
                "_topic_key": topic_group,
                "_selection_priority": selection_priority,
                "_question_order": question_order,
            })
    return _balance_technical_candidates(candidates, question_count)


def _balance_technical_candidates(
    candidates: list[dict[str, Any]],
    question_count: int,
) -> list[dict[str, Any]]:
    ordered_candidates = sorted(
        candidates,
        key=lambda item: (
            int(item["_selection_priority"]),
            str(item["_topic_key"]),
            str(item["skill_name"]).casefold(),
            int(item["_question_order"]),
        ),
    )
    unique = _dedupe_candidates(ordered_candidates)
    topic_buckets: dict[str, dict[str, list[dict[str, Any]]]] = {}
    topic_priorities: dict[str, int] = {}
    skill_priorities: dict[tuple[str, str], int] = {}
    for candidate in unique:
        topic = str(candidate["_topic_key"])
        skill = str(candidate["skill_name"])
        topic_buckets.setdefault(topic, {}).setdefault(skill, []).append(candidate)
        priority = int(candidate["_selection_priority"])
        topic_priorities[topic] = min(topic_priorities.get(topic, priority), priority)
        skill_key = (topic, skill)
        skill_priorities[skill_key] = min(skill_priorities.get(skill_key, priority), priority)

    topic_order = sorted(
        topic_buckets,
        key=lambda topic: (topic_priorities[topic], topic),
    )
    skill_order = {
        topic: sorted(
            topic_buckets[topic],
            key=lambda skill: (skill_priorities[(topic, skill)], skill.casefold()),
        )
        for topic in topic_order
    }
    skill_cursors = {topic: 0 for topic in topic_order}
    active_skills = {
        str(candidate["skill_name"])
        for candidate in unique
    }
    per_skill_limit = max(1, ceil(question_count / max(1, len(active_skills))))
    selected_per_skill: dict[str, int] = {}
    candidate_cursors = {
        (topic, skill): 0
        for topic in topic_order
        for skill in skill_order[topic]
    }
    balanced: list[dict[str, Any]] = []

    def next_for_topic(topic: str) -> dict[str, Any] | None:
        skills = skill_order[topic]
        for offset in range(len(skills)):
            cursor = (skill_cursors[topic] + offset) % len(skills)
            skill = skills[cursor]
            key = (topic, skill)
            if selected_per_skill.get(skill, 0) >= per_skill_limit:
                continue
            index = candidate_cursors[key]
            available = topic_buckets[topic][skill]
            if index < len(available):
                candidate_cursors[key] += 1
                skill_cursors[topic] = (cursor + 1) % len(skills)
                selected_per_skill[skill] = selected_per_skill.get(skill, 0) + 1
                return available[index]
        return None

    while True:
        added = False
        for priority_round in range(2):
            for topic in topic_order:
                weight = 2 if topic_priorities[topic] == 0 else 1
                if priority_round >= weight:
                    continue
                candidate = next_for_topic(topic)
                if candidate is not None:
                    balanced.append(candidate)
                    added = True
        if not added:
            break
    return balanced


def _looks_like_project_title(line: str) -> tuple[bool, str]:
    cleaned = _clean_snippet(line)
    explicit = re.match(
        r"^(?:project(?:\s+(?:title|name|\d+))?)\s*[:\-]\s*(.+)$",
        cleaned,
        re.IGNORECASE,
    )
    if explicit:
        return True, explicit.group(1).strip()
    if (
        not cleaned
        or len(cleaned) > 140
        or len(cleaned.split()) > 14
        or re.search(r"[.!?]\s*$", cleaned)
        or FIELD_LABEL.match(cleaned)
        or ACTION_VERB.match(cleaned)
    ):
        return False, ""
    return True, cleaned


def _extract_projects(project_lines: list[str]) -> list[ProjectEvidence]:
    blocks: list[list[str]] = []
    current: list[str] = []
    for raw_line in project_lines:
        if not raw_line.strip():
            if current:
                blocks.append(current)
                current = []
            continue
        is_title, _ = _looks_like_project_title(raw_line)
        if is_title and current:
            blocks.append(current)
            current = []
        current.append(_clean_snippet(raw_line))
    if current:
        blocks.append(current)

    projects: list[ProjectEvidence] = []
    for block in blocks:
        clean_lines = _unique_snippets(block)
        if not clean_lines:
            continue
        title_match, extracted_title = _looks_like_project_title(clean_lines[0])
        title = extracted_title if title_match else None
        body = clean_lines[1:] if title_match else clean_lines
        projects.append(ProjectEvidence(title=title, lines=tuple(body)))
    return projects


def _project_reference(project: ProjectEvidence) -> str:
    return f"“{project.title}”" if project.title else "this project entry"


def _project_candidates(projects: list[ProjectEvidence]) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for index, project in enumerate(projects):
        project_ref = _project_reference(project)
        full_text = "\n".join([project.title or "", *project.lines])
        problem_lines = [
            line for line in project.lines
            if re.search(r"\b(problem|objective|goal|aim|purpose|designed to|intended to|addresses?)\b", line, re.IGNORECASE)
        ]
        contribution_lines = [
            line for line in project.lines
            if re.search(r"\b(i|my|we|our|implemented|built|developed|designed|created|led|contributed)\b", line, re.IGNORECASE)
        ]
        outcome_lines = [
            line for line in project.lines
            if re.search(r"\b(result|outcome|accuracy|precision|recall|f1|improved|reduced|increased|achieved|performance|impact)\b|\b\d+(?:\.\d+)?\s*%", line, re.IGNORECASE)
        ]

        problem_question = f"What problem or need does {project_ref} address?"
        if problem_lines:
            problem_answer = (
                f"The project description states: “{problem_lines[0]}”. That is the "
                "documented problem or goal. [Add context about users or constraints "
                "only if it is accurate.]"
            )
            problem_basis = "resume_evidence"
            problem_evidence = [problem_lines[0]]
        elif project.title:
            problem_answer = (
                f"The resume names the project {project_ref}, but it does not state "
                "the specific problem or need. [Explain the actual problem and why "
                "it mattered; do not add an outcome that you did not verify.]"
            )
            problem_basis = "personalization_prompt"
            problem_evidence = []
        else:
            problem_answer = (
                "The resume includes a project entry but does not identify its "
                "problem or goal. [Explain the actual problem and why it mattered.]"
            )
            problem_basis = "personalization_prompt"
            problem_evidence = []
        candidates.append({
            "category": "project_based",
            "question": problem_question,
            "sample_answer": problem_answer,
            "simple_answer": problem_answer,
            "important_points": [
                "State the problem or need before describing the solution.",
                "Identify the intended user or system only if documented.",
                "Do not claim an impact without verified evidence.",
            ],
            "interview_tip": "Keep the problem statement separate from the implementation and result.",
            "knowledge_basis": problem_basis,
            "evidence": problem_evidence,
            "dedupe_key": f"project:{index}:problem",
        })

        contribution_question = f"Which part of {project_ref} did you personally contribute to?"
        if contribution_lines:
            contribution_answer = (
                f"The resume describes: “{contribution_lines[0]}”. I would clarify "
                "which part was my own work and which was shared with others. "
                "[Add your actual contribution only.]"
            )
            contribution_basis = "resume_evidence"
            contribution_evidence = [contribution_lines[0]]
        else:
            contribution_answer = (
                f"The resume identifies {project_ref} but does not specify an "
                "individual contribution. [Add your actual responsibility, the part "
                "you completed, and any team context. Do not claim another person's work.]"
            )
            contribution_basis = "personalization_prompt"
            contribution_evidence = []
        candidates.append({
            "category": "project_based",
            "question": contribution_question,
            "sample_answer": contribution_answer,
            "simple_answer": contribution_answer,
            "important_points": [
                "Use first-person language for your own work.",
                "Separate individual tasks from team output.",
                "Mention a tool or method only if the project text supports it.",
            ],
            "interview_tip": "Be precise about your role; do not take credit for work you did not do.",
            "knowledge_basis": contribution_basis,
            "evidence": contribution_evidence,
            "dedupe_key": f"project:{index}:contribution",
        })

        if outcome_lines:
            outcome_answer = (
                f"The resume reports: “{outcome_lines[0]}”. The text itself is not "
                "independently verified. [Explain how you measured the result and "
                "what comparison was used, if you can substantiate it.]"
            )
            outcome_basis = "resume_evidence"
            outcome_evidence = [outcome_lines[0]]
        else:
            outcome_answer = (
                f"The resume does not state a verified outcome for {project_ref}. "
                "[Share a result only if you measured or can otherwise verify it; "
                "otherwise describe what you learned.]"
            )
            outcome_basis = "personalization_prompt"
            outcome_evidence = []
        candidates.append({
            "category": "project_based",
            "question": f"What result or outcome from {project_ref} can you verify?",
            "sample_answer": outcome_answer,
            "simple_answer": outcome_answer,
            "important_points": [
                "Separate measured outcomes from goals.",
                "Name the measurement or comparison only if known.",
                "It is acceptable to describe learning when no metric was recorded.",
            ],
            "interview_tip": "Never invent a metric; explain the evidence behind any number you mention.",
            "knowledge_basis": outcome_basis,
            "evidence": outcome_evidence,
            "dedupe_key": f"project:{index}:outcome",
        })

        project_skills = extract_skills(full_text)
        for skill in project_skills:
            bank = TECHNICAL_QUESTION_BANK.get(SKILL_BANK_KEYS.get(skill.name.casefold(), ""))
            if not bank:
                continue
            line = next(
                iter(_matching_lines(
                    [*([project.title] if project.title else []), *project.lines],
                    [skill.name, *skill.aliases],
                )),
                "",
            )
            if not line:
                continue
            description = _skill_explanation(skill.name)
            answer = (
                f"The project text lists {skill.name} in this detail: “{line}”. "
                f"{description} The resume does not state every design choice. "
                "[Explain the specific role it played and your own contribution.]"
            )
            candidates.append({
                "category": "project_based",
                "question": f"What role does {skill.name} play in {project_ref}?",
                "sample_answer": answer,
                "simple_answer": answer,
                "important_points": [
                    f"Explain what {skill.name} contributes to the project.",
                    "Connect the tool to a documented implementation detail.",
                    "Distinguish your own work from the overall project.",
                ],
                "interview_tip": "Describe the actual component that used the technology; avoid guessing its purpose.",
                "knowledge_basis": "resume_evidence",
                "evidence": [line],
                "dedupe_key": f"project:technology:{skill.name.casefold()}",
            })

        for method in PROJECT_METHODS:
            matching_lines = _matching_lines(list(project.lines), method.markers)
            if not matching_lines and project.title:
                matching_lines = _matching_lines([project.title], method.markers)
            if not matching_lines:
                continue
            answer = (
                f"{method.answer} The resume supports the term in this project "
                f"detail: “{matching_lines[0]}”."
            )
            candidates.append({
                "category": "project_based",
                "question": method.question.format(project=project_ref),
                "sample_answer": answer,
                "simple_answer": answer,
                "important_points": list(method.important_points),
                "interview_tip": method.interview_tip,
                "knowledge_basis": "general_technical_knowledge",
                "evidence": [matching_lines[0]],
                "dedupe_key": method.concept,
            })

        if re.search(r"\buav\b", full_text, re.IGNORECASE) and re.search(
            r"\btraffic management\b", full_text, re.IGNORECASE
        ):
            uav_question = f"What traffic-management problem does {project_ref} address?"
            uav_answer = (
                "A UAV is an unmanned aerial vehicle. The project title indicates "
                "a UAV traffic-management context, but the resume does not specify "
                "the exact operational problem. [Describe the real traffic problem, "
                "constraints, and users your project addressed.]"
            )
            title_evidence = [project.title] if project.title else []
            candidates.append({
                "category": "project_based",
                "question": uav_question,
                "sample_answer": uav_answer,
                "simple_answer": uav_answer,
                "important_points": [
                    "Explain the actual traffic-management challenge.",
                    "Describe the operating constraints only if known.",
                    "Do not imply a deployed system or measured outcome unless documented.",
                ],
                "interview_tip": "Define the problem before explaining a multi-agent or learning approach.",
                "knowledge_basis": "general_technical_knowledge",
                "evidence": title_evidence,
                "dedupe_key": f"project:{index}:uav-traffic",
            })
    return candidates


def _skill_explanation(skill_name: str) -> str:
    explanations = {
        "python": "Python is a general-purpose programming language with a broad standard library and ecosystem.",
        "sql": "SQL is used to define, query, and manipulate relational data.",
        "reinforcement learning": "Reinforcement learning trains an agent to choose actions using feedback such as rewards.",
        "machine learning": "Machine learning methods fit patterns from data to make predictions or discover structure.",
        "deep learning": "Deep learning uses multi-layer neural networks to learn representations from data.",
        "natural language processing": "Natural language processing covers computational methods for working with human language.",
        "computer vision": "Computer vision covers computational methods for interpreting image or video data.",
    }
    return explanations.get(
        skill_name.casefold(),
        f"{skill_name} is a technical tool or method identified in the project text.",
    )


def _resume_fact_answer(section: str, evidence: str, prompt: str) -> str:
    section_name = {
        "education": "education",
        "technical_skills": "technical-skills",
        "experience_training": "experience or training",
        "certifications": "certification",
        "projects": "project",
    }.get(section, "resume")
    return (
        f"The {section_name} entry states: “{evidence}”. "
        f"{prompt} Add only details you can verify."
    )


def _resume_candidates(
    sections: dict[str, list[str]],
    skill_records: dict[str, dict[str, Any]],
    projects: list[ProjectEvidence],
) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for index, line in enumerate(_unique_snippets(sections["education"])[:4]):
        answer = _resume_fact_answer(
            "education",
            line,
            "Connect the stated study to one relevant concept or course",
        )
        candidates.append({
            "category": "resume_based",
            "question": f"Your Education section includes “{line}”. What part of that study is most relevant to this role?",
            "sample_answer": answer,
            "simple_answer": answer,
            "important_points": ["Name the specific topic or course.", "Explain its relevance without overstating practical experience."],
            "interview_tip": "Use a concrete course or learning example only if it appears in your background.",
            "knowledge_basis": "resume_evidence",
            "evidence": [line],
            "dedupe_key": f"resume:education:{index}",
        })

    skill_lines = _unique_snippets(sections["technical_skills"])
    for index, (skill_key, record) in enumerate(skill_records.items()):
        skill = str(record["name"])
        matching = _matching_lines(skill_lines, record["aliases"])
        evidence = (matching or record["evidence"])[:1]
        resume_mention = "lists" if matching else "mentions"
        resume_examples = [
            line
            for section_name in ("projects", "experience_training")
            for line in sections[section_name]
            if line and _matching_lines([line], record["aliases"])
        ]
        if resume_examples:
            example = resume_examples[0]
            answer = (
                f"The resume includes this example: “{example}”. "
                f"Use that statement to explain how {skill} appears in the work, "
                "then clarify your own role. [Add details only if accurate.]"
            )
            evidence = [example]
        else:
            answer = (
                f"The resume {resume_mention} {skill}, but the available text does "
                "not connect it to a specific task. "
                f"[Give a real project or task where you used {skill}, if applicable; "
                "do not imply experience from the skills list alone.]"
            )
        candidates.append({
            "category": "resume_based",
            "question": f"Your resume {resume_mention} {skill}. Which specific resume example best demonstrates your knowledge of it?",
            "sample_answer": answer,
            "simple_answer": answer,
            "important_points": [
                f"Connect {skill} to a specific task only if the resume supports it.",
                "Explain your own contribution.",
                "Avoid claiming proficiency beyond the evidence.",
            ],
            "interview_tip": "A skills list is not the same as a detailed example; be precise about your level.",
            "knowledge_basis": "resume_evidence" if resume_examples else "personalization_prompt",
            "evidence": evidence,
            "dedupe_key": f"resume:skill:{skill_key}",
        })

    for section in ("experience_training", "certifications"):
        label = "training or experience" if section == "experience_training" else "certification"
        for index, line in enumerate(_unique_snippets(sections[section])[:5]):
            if len(line.split()) < 2:
                continue
            question = (
                f"What did you learn or do in the {label} entry “{line}”?"
                if section == "experience_training"
                else f"What knowledge or skill does the certification “{line}” represent?"
            )
            prompt = (
                "Explain the task or learning that the resume explicitly describes."
                if section == "experience_training"
                else "Describe the certification's actual scope and how you applied it"
            )
            answer = _resume_fact_answer(section, line, prompt)
            candidates.append({
                "category": "resume_based",
                "question": question,
                "sample_answer": answer,
                "simple_answer": answer,
                "important_points": [
                    "Separate documented facts from details you add verbally.",
                    "Do not claim duties or certification scope that the entry does not support.",
                ],
                "interview_tip": "Give a concise example only when it reflects your own experience.",
                "knowledge_basis": "resume_evidence",
                "evidence": [line],
                "dedupe_key": f"resume:{section}:{index}",
            })

    for index, project in enumerate(projects[:5]):
        project_ref = _project_reference(project)
        relevant = next(iter(project.lines), project.title or "")
        if relevant:
            answer = (
                f"The resume includes {project_ref}. Its supporting detail is: "
                f"“{relevant}”. [Explain which part reflects your own work and how "
                "it relates to the role, using only accurate details.]"
            )
            evidence = [relevant]
            basis = "resume_evidence"
        else:
            answer = (
                f"The resume lists {project_ref} but provides no description. "
                "[Summarize its purpose, your contribution, and one verified result.]"
            )
            evidence = []
            basis = "personalization_prompt"
        candidates.append({
            "category": "resume_based",
            "question": f"Your Projects section includes {project_ref}. Which detail best demonstrates your current preparation?",
            "sample_answer": answer,
            "simple_answer": answer,
            "important_points": [
                "Start from a detail actually present in the resume.",
                "Clarify your own contribution.",
                "Avoid adding an unverified result.",
            ],
            "interview_tip": "Keep your explanation consistent with the project description.",
            "knowledge_basis": basis,
            "evidence": evidence,
            "dedupe_key": f"resume:project:{index}",
        })
    return candidates


def _hr_candidates(
    resume_text: str,
    sections: dict[str, list[str]],
    skill_records: dict[str, dict[str, Any]],
    projects: list[ProjectEvidence],
    job_description: str | None,
    job_title: str | None,
) -> list[dict[str, Any]]:
    education = next(iter(_unique_snippets(sections["education"])), "")
    project = next(iter(projects), None)
    project_detail = next(iter(project.lines), "") if project else ""
    project_name = project.title if project else ""
    skill = next(iter(skill_records.values()), None)
    skill_name = str(skill["name"]) if skill else ""
    skill_evidence = next(iter(skill["evidence"]), "") if skill else ""
    job_line = next(iter(_unique_snippets((job_description or "").splitlines())), "")
    has_ai_ml = bool(re.search(
        r"\b(?:artificial intelligence|machine learning|ai\s*/\s*ml|ai\s*&\s*ml)\b",
        resume_text,
        re.IGNORECASE,
    ))

    question_specs: list[tuple[str, str, str, list[str], str, list[str], str]] = []
    intro_facts = [fact for fact in (education, skill_evidence, project_detail) if fact]
    intro = (
        "I am [your name] and [your current study or role]. "
        + (f"My resume records “{education}”. " if education else "")
        + (f"My technical skills include {skill_name}. " if skill_name else "")
        + (f"It also describes “{project_detail}”. " if project_detail else "")
        + "I am looking for [the kind of opportunity you want] where I can keep learning and contribute. "
        "[Replace each bracketed item with an accurate personal detail.]"
    )
    question_specs.append((
        "Tell me about yourself.",
        intro,
        "A concise introduction usually covers your current study or role, one or two relevant strengths, and the opportunity you seek.",
        ["State your current study or role.", "Choose one relevant resume fact.", "Finish with the opportunity you want."],
        "Keep this to about a minute and use only details you can support.",
        intro_facts[:3],
        "resume_evidence" if intro_facts else "personalization_prompt",
    ))

    field_question = (
        "Why did you choose Artificial Intelligence and Machine Learning?"
        if has_ai_ml
        else "Why did you choose your field of study?"
    )
    field_answer = (
        f"I chose [your field] because [your actual reason]. My resume records "
        f"“{education}”. If accurate, I would connect that study to [a topic you genuinely explored]. "
        "I want to deepen that knowledge through practical work. [Personalize the reason; "
        "the resume does not state your motivation.]"
        if education
        else "I chose [your field] because [your actual reason]. I became interested in it through [a real class, activity, or experience]. I want to keep building my knowledge and apply it to useful problems. [The motivation and example must come from you.]"
    )
    question_specs.append((
        field_question,
        field_answer,
        "A credible answer connects a genuine reason to one relevant learning experience.",
        ["Give your real reason.", "Mention a course or activity only if it happened.", "Connect it to what you want to learn next."],
        "Avoid giving a reason just because it sounds impressive; make it yours.",
        [education] if education else [],
        "resume_evidence" if education else "personalization_prompt",
    ))

    strength_answer = (
        f"One strength I can support is [a strength that is genuinely yours]. My resume "
        f"includes “{skill_evidence}”. I can explain how that example reflects the strength "
        "and what my own role was. [Do not claim an outcome that is not documented.]"
        if skill_evidence
        else "One strength I am developing is [a genuine strength]. A real example is [a specific situation and what you did]. I can explain what I learned without overstating the result."
    )
    question_specs.append((
        "What is one of your strengths?",
        strength_answer,
        "A strength is more convincing when supported by a specific, truthful example.",
        ["Name one relevant strength.", "Use a real example.", "Explain your own action."],
        "Do not treat a detected skill as proof of a personal trait; choose a strength you can honestly support.",
        [skill_evidence] if skill_evidence else [],
        "resume_evidence" if skill_evidence else "personalization_prompt",
    ))
    question_specs.append((
        "What is one weakness you are actively improving?",
        "One area I am improving is [a genuine development area]. I am working on it by [a specific step you actually take], and I check progress by [a realistic measure]. [Choose a weakness that is honest and appropriate to discuss.]",
        "A useful answer names a real development area and a concrete improvement action without disguising a strength as a weakness.",
        ["Choose a genuine, manageable area.", "Describe an action already taken.", "Do not claim progress you cannot support."],
        "Avoid a rehearsed cliché; explain what you are doing differently.",
        [],
        "personalization_prompt",
    ))

    hire_evidence = [fact for fact in (skill_evidence, project_detail) if fact]
    hire_answer = (
        "My resume records "
        + " and ".join(f"“{fact}”" for fact in hire_evidence[:2])
        + ". These are details from my background that I can discuss. I would bring [a genuine strength] and continue learning in areas where I have less experience. [Connect this to the actual role without claiming skills not listed.]"
        if hire_evidence
        else "I can offer [a genuine strength] and [a relevant foundation from your education or practice]. I would bring a willingness to learn and a clear understanding of what I still need to develop. [Add evidence from your actual background.]"
    )
    question_specs.append((
        "Why should we hire you?",
        hire_answer,
        "Connect verified preparation to the role and acknowledge areas still being developed.",
        ["Use one or two role-relevant facts.", "Explain what you can contribute now.", "Be honest about gaps."],
        "Do not claim to be the best candidate; show a specific fit instead.",
        hire_evidence[:2],
        "resume_evidence" if hire_evidence else "personalization_prompt",
    ))
    question_specs.append((
        "What are your career goals?",
        "My near-term goal is to [name a role or capability you genuinely want to build]. I am interested in [a direction that fits your background], and I plan to make progress through [a realistic learning or project step]. [Personalize the time frame and goal.]",
        "A clear answer gives a near-term direction and a realistic way to develop.",
        ["Describe a genuine near-term goal.", "Keep the direction consistent with your interests.", "Name a practical next step."],
        "Choose a goal that leaves room to grow rather than promising a fixed title or timeline.",
        [education] if education else [],
        "resume_evidence" if education else "personalization_prompt",
    ))
    challenge_answer = (
        f"My resume describes “{project_detail}”. To explain a challenge, I would add "
        "[the actual obstacle], what I personally tried, and what I learned. "
        "[The resume detail does not state that this was a challenge or how it was resolved.]"
        if project_detail
        else "A challenge I handled was [a real situation]. I responded by [your actions] and learned [a genuine lesson]. [Use an example from study, work, or a project only if it happened.]"
    )
    question_specs.append((
        "How do you handle challenges?",
        challenge_answer,
        "A structured answer describes the situation, your action, and a truthful result or lesson.",
        ["Choose a real challenge.", "Explain your own action.", "Do not invent a successful outcome."],
        "If the resume does not record the challenge, use a real example and make that distinction clear.",
        [project_detail] if project_detail else [],
        "resume_evidence" if project_detail else "personalization_prompt",
    ))
    teamwork_line = next(
        (
            line
            for line in [*sections["experience_training"], *sections["projects"]]
            if re.search(r"\b(team|collaborat|coordinat|colleague|partner)\w*\b", line, re.IGNORECASE)
        ),
        "",
    )
    teamwork_answer = (
        f"The resume mentions “{teamwork_line}”. I would explain what I personally "
        "contributed, how the group coordinated, and what I learned. [Add only the "
        "actual team arrangement and your role.]"
        if teamwork_line
        else "I try to work well in a team by [a real behavior you use], listening to others and communicating clearly. [Add a true example, your contribution, and how the team handled the work; the resume does not document a team example.]"
    )
    question_specs.append((
        "How do you work in a team?",
        teamwork_answer,
        "Interviewers are looking for communication, accountability, and respect for shared work.",
        ["Use a real team situation.", "Separate your contribution from the team's result.", "Explain how you communicated."],
        "Do not invent a team project if your resume does not include one.",
        [teamwork_line] if teamwork_line else [],
        "resume_evidence" if teamwork_line else "personalization_prompt",
    ))
    if project_detail:
        proud_answer = (
            f"A project I could discuss is {project_name and f'“{project_name}”' or 'this project'}. "
            f"The resume describes “{project_detail}”. I would add why it mattered to me, "
            "what I personally contributed, and a result only if I can verify it. "
            "[Say you are proud of it only if that is true; the resume does not state those personal details.]"
        )
    elif project_name:
        proud_answer = (
            f"A project I could discuss is “{project_name}”, which is named in my resume. "
            "The resume does not provide its description. [Explain why you are proud of it "
            "only if that is true, and add its purpose and your actual contribution.]"
        )
    else:
        proud_answer = (
            "I am proud of [a real project or piece of work] because [why it mattered to you]. "
            "My role was [your actual contribution], and I learned [a genuine lesson]. "
            "[Do not invent impact or results.]"
        )
    question_specs.append((
        "Describe a project you are proud of.",
        proud_answer,
        "Choose a project you can explain in detail and distinguish your contribution from the team's work.",
        ["Name the project.", "Explain why it matters to you.", "State your own contribution and verified outcome."],
        "Personal pride is yours to explain; the resume can support the project facts but not your feelings.",
        [fact for fact in (project_name, project_detail) if fact][:2],
        "resume_evidence" if project_name or project_detail else "personalization_prompt",
    ))
    role = job_title.strip() if isinstance(job_title, str) and job_title.strip() else "[role title]"
    role_answer = (
        f"I am interested in {role} because [your genuine reason for this role]. "
        + (f"The job description mentions “{job_line}”. " if job_line else "")
        + "My resume provides [a relevant skill or project you can discuss], and I would like to develop further in [an accurate growth area]. [Replace placeholders with your own reasons and experience.]"
    )
    question_specs.append((
        "Why are you interested in this role?",
        role_answer,
        "Connect a genuine interest to the role's real work and your verified preparation.",
        ["Give a role-specific reason.", "Reference the job description when available.", "Identify one learning goal honestly."],
        "Avoid repeating the job description; explain what genuinely interests you.",
        [job_line] if job_line else ([skill_evidence] if skill_evidence else []),
        "resume_and_job_evidence" if job_line and skill_evidence else "job_requirement" if job_line else "resume_evidence" if skill_evidence else "personalization_prompt",
    ))

    candidates: list[dict[str, Any]] = []
    for index, (question, answer, _, points, tip, evidence, basis) in enumerate(question_specs):
        candidates.append({
            "category": "hr",
            "question": question,
            "sample_answer": answer,
            "simple_answer": answer,
            "important_points": points,
            "interview_tip": tip,
            "knowledge_basis": basis,
            "evidence": _unique_snippets(evidence),
            "dedupe_key": f"hr:{index}",
        })
    return candidates


def _question_tokens(question: str) -> list[str]:
    return [
        token for token in re.findall(r"[a-z0-9]+", question.casefold())
        if token not in QUESTION_WORDS
    ]


def _near_duplicate(left: str, right: str) -> bool:
    left_tokens = _question_tokens(left)
    right_tokens = _question_tokens(right)
    if not left_tokens or not right_tokens:
        return False
    left_text = " ".join(left_tokens)
    right_text = " ".join(right_tokens)
    if SequenceMatcher(None, left_text, right_text).ratio() >= 0.88:
        return True
    left_set = set(left_tokens)
    right_set = set(right_tokens)
    return len(left_set & right_set) / len(left_set | right_set) >= 0.82


def _dedupe_candidates(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    unique: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    seen_questions: list[str] = []
    for candidate in candidates:
        dedupe_key = str(candidate["dedupe_key"])
        question = str(candidate["question"])
        if dedupe_key in seen_keys or any(
            _near_duplicate(question, existing) for existing in seen_questions
        ):
            continue
        seen_keys.add(dedupe_key)
        seen_questions.append(question)
        candidate["evidence"] = _unique_snippets(candidate.get("evidence"))
        unique.append(candidate)
    return unique


def _select_questions(
    category: str,
    question_count: int,
    pools: dict[str, list[dict[str, Any]]],
) -> list[dict[str, Any]]:
    if category != "mixed":
        selected = _dedupe_candidates(pools.get(category, []))[:question_count]
        return [_public_question(item) for item in selected]

    category_order = (
        "technical",
        "hr",
        "resume_based",
        "project_based",
        "job_description_based",
    )
    available = [
        name for name in category_order
        if _dedupe_candidates(pools.get(name, []))
    ]
    cursors = {name: 0 for name in available}
    selected: list[dict[str, Any]] = []
    selected_questions: list[str] = []
    selected_keys: set[str] = set()
    while len(selected) < question_count:
        changed = False
        for name in available:
            candidates = _dedupe_candidates(pools.get(name, []))
            while cursors[name] < len(candidates):
                candidate = candidates[cursors[name]]
                cursors[name] += 1
                question = str(candidate["question"])
                key = str(candidate["dedupe_key"])
                if key in selected_keys or any(
                    _near_duplicate(question, existing) for existing in selected_questions
                ):
                    continue
                selected.append(candidate)
                selected_questions.append(question)
                selected_keys.add(key)
                changed = True
                break
            if len(selected) >= question_count:
                break
        if not changed:
            break
    return [_public_question(item) for item in selected]


def _public_question(candidate: dict[str, Any]) -> dict[str, Any]:
    return {
        key: value
        for key, value in candidate.items()
        if key != "dedupe_key" and not key.startswith("_")
    }


def generate_interview_preparation(
    resume_text: str,
    resume_skills: list[dict[str, Any]],
    category: str,
    difficulty: str,
    question_count: int,
    job_description: str | None = None,
    job_title: str | None = None,
) -> list[dict[str, Any]]:
    sections = _parse_resume_sections(resume_text)
    skill_records = _skill_records(resume_text, resume_skills)
    job_records = _job_skill_records(job_description)
    projects = _extract_projects(sections["projects"])
    pools = {
        "technical": _knowledge_candidates(
            "technical",
            skill_records,
            job_records,
            difficulty,
            question_count,
        ),
        "hr": _hr_candidates(
            resume_text,
            sections,
            skill_records,
            projects,
            job_description,
            job_title,
        ),
        "resume_based": _resume_candidates(sections, skill_records, projects),
        "project_based": _project_candidates(projects),
        "job_description_based": _knowledge_candidates(
            "job_description_based",
            skill_records,
            job_records,
            difficulty,
            question_count,
        ),
    }
    return _select_questions(category, question_count, pools)
