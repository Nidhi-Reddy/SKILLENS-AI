"""SkillLens Academy question bank.

Skill banks have 3 levels x 3 questions. Category banks (fallback for skills without a dedicated bank) have 2 levels x 3.
Level 4 is the timed "Boss Round" assembled from the hardest questions available for the skill.
Format: q(level, question, options, correct_index, explanation, code=None)
"""
from typing import Dict, List, Any, Optional


def q(level: int, text: str, opts: List[str], ans: int, why: str, code: Optional[str] = None) -> Dict[str, Any]:
    return {"level": level, "question": text, "options": opts, "answer": ans, "explanation": why, "code": code}


SKILL_BANK: Dict[str, List[Dict[str, Any]]] = {
    "Python": [
        q(1, "What does len({'a': 1, 'b': 2}) return?", ["1", "2", "3", "It raises an error"], 1, "len() of a dict counts its keys, and there are two keys."),
        q(1, "Which of these built-in types is immutable?", ["list", "dict", "tuple", "set"], 2, "Tuples cannot be changed after creation; lists, dicts and sets can."),
        q(1, "What is printed?", ["1", "3", "-1", "IndexError"], 1, "Negative indices count from the end, so x[-1] is the last element.", "x = [1, 2, 3]\nprint(x[-1])"),
        q(2, "What is printed?", ["[1] [2]", "[1, 2] [1, 2]", "[1] [1, 2]", "[2] [2]"], 1, "The default list is created once and shared between calls, so both results are the same list.", "def f(a, b=[]):\n    b.append(a)\n    return b\nprint(f(1), f(2))"),
        q(2, "What does [x * x for x in range(4)] evaluate to?", ["[1, 4, 9, 16]", "[0, 1, 4, 9]", "[0, 1, 2, 3]", "[0, 2, 4, 6]"], 1, "range(4) yields 0..3, and each value is squared."),
        q(2, "Which keyword turns a function into a generator?", ["return", "yield", "async", "lambda"], 1, "A function containing yield returns a generator object and produces values lazily."),
        q(3, "Why do CPU-bound threads not run in parallel in standard CPython?", ["Threads are not supported", "The Global Interpreter Lock", "Python is interpreted", "Memory is immutable"], 1, "The GIL lets only one thread execute Python bytecode at a time; use multiprocessing for CPU-bound work."),
        q(3, "What does functools.lru_cache do?", ["Limits recursion depth", "Caches return values keyed by arguments", "Locks a function across threads", "Compiles a function to C"], 1, "It memoizes results so repeated calls with the same arguments are returned from the cache."),
        q(3, "What is printed?", ["True True", "True False", "False False", "False True"], 1, "== compares values (equal), while 'is' compares object identity (two different lists).", "a = [1]\nb = [1]\nprint(a == b, a is b)"),
    ],
    "Java": [
        q(1, "Which keyword creates a new object?", ["make", "new", "create", "alloc"], 1, "Objects are instantiated with the new keyword."),
        q(1, "Which is the standard entry point of a Java program?", ["static void start()", "public static void main(String[] args)", "void main()", "public void run()"], 1, "The JVM looks for public static void main(String[] args)."),
        q(1, "Which primitive type holds a 64-bit integer?", ["int", "short", "long", "byte"], 2, "long is 64-bit; int is 32-bit."),
        q(2, "How do == and equals() differ for two String objects?", ["They are identical", "== compares references, equals() compares content", "== compares content, equals() compares references", "equals() only works on null"], 1, "== checks whether both variables point to the same object; equals() compares the characters."),
        q(2, "Which collection does not allow duplicate elements?", ["ArrayList", "LinkedList", "HashSet", "Vector"], 2, "A Set holds unique elements."),
        q(2, "What does declaring a class final do?", ["Prevents instantiation", "Prevents subclassing", "Makes all fields static", "Makes it abstract"], 1, "A final class cannot be extended."),
        q(3, "Which statement about HashMap is true?", ["It is synchronized", "It allows one null key", "It keeps insertion order", "It forbids null values"], 1, "HashMap permits one null key and many null values, is unsynchronized and unordered."),
        q(3, "What does the garbage collector reclaim?", ["Objects that are unreachable", "All local variables", "Static fields", "Classes in use"], 0, "Objects with no live references from GC roots are eligible for collection."),
        q(3, "Which must be declared or caught by the compiler?", ["NullPointerException", "IOException", "ArithmeticException", "IllegalArgumentException"], 1, "IOException is a checked exception; the others are unchecked runtime exceptions."),
    ],
    "JavaScript": [
        q(1, "What does typeof null return?", ["\"null\"", "\"undefined\"", "\"object\"", "\"number\""], 2, "This is a long-standing quirk: typeof null is \"object\"."),
        q(1, "Which keyword declares a block-scoped variable?", ["var", "let", "def", "dim"], 1, "let (and const) are block scoped; var is function scoped."),
        q(1, "What does \"5\" + 3 evaluate to?", ["8", "\"53\"", "NaN", "Error"], 1, "With a string operand, + concatenates, giving \"53\"."),
        q(2, "What does 0.1 + 0.2 === 0.3 evaluate to?", ["true", "false", "undefined", "Throws"], 1, "Binary floating point makes 0.1 + 0.2 equal 0.30000000000000004."),
        q(2, "What does Array.prototype.map return?", ["The original array", "A new array", "undefined", "A single value"], 1, "map returns a new array of the callback's results and does not mutate the original."),
        q(2, "How does === differ from ==?", ["No difference", "=== does not coerce types", "=== is slower only", "== compares references"], 1, "Strict equality checks type and value without coercion."),
        q(3, "What is logged?", ["0 1 2", "3 3 3", "undefined x3", "0 0 0"], 1, "var is function scoped, so all callbacks see the final i, which is 3.", "for (var i = 0; i < 3; i++) {\n  setTimeout(() => console.log(i), 0);\n}"),
        q(3, "When does Promise.all reject?", ["When all promises reject", "When any promise rejects", "Never", "After a timeout"], 1, "Promise.all rejects as soon as one input promise rejects."),
        q(3, "Which runs first?", ["setTimeout callback", "Promise.then callback", "They run simultaneously", "Order is random"], 1, "Microtasks (promise callbacks) run before the next macrotask such as setTimeout.", "setTimeout(() => console.log('A'), 0);\nPromise.resolve().then(() => console.log('B'));"),
    ],
    "TypeScript": [
        q(1, "TypeScript is a typed superset of which language?", ["Java", "JavaScript", "C#", "Python"], 1, "TypeScript adds static types on top of JavaScript and compiles to it."),
        q(1, "What does let n: number = 5; declare?", ["A number-typed variable", "A function", "A class", "A module"], 0, "The annotation constrains n to number values."),
        q(1, "What must you do before using a value of type unknown?", ["Nothing", "Narrow its type", "Cast it to any", "Delete it"], 1, "unknown forces a type check or assertion before use, unlike any."),
        q(2, "Which construct supports declaration merging?", ["type alias", "interface", "enum const", "namespace import"], 1, "Interfaces with the same name merge; type aliases cannot."),
        q(2, "What does the readonly modifier do?", ["Hides a property", "Prevents reassignment after initialization", "Makes it optional", "Makes it static"], 1, "A readonly property cannot be assigned to after construction."),
        q(2, "What does Partial<T> produce?", ["T with all properties optional", "T with all properties required", "A readonly T", "An array of T"], 0, "Partial makes every property of T optional."),
        q(3, "What does keyof T give?", ["The values of T", "A union of T's property names", "The type of T's first key", "An array of keys"], 1, "keyof yields the union of known property-name literals."),
        q(3, "What does the never type represent?", ["Any value", "Values that never occur", "Null only", "Optional values"], 1, "never is for unreachable code and functions that never return."),
        q(3, "What does <T extends { id: number }> mean?", ["T is exactly { id: number }", "T must have at least an id: number property", "T is optional", "T is a class"], 1, "A generic constraint requires T to be assignable to the given shape."),
    ],
    "C++": [
        q(1, "Which operator accesses a member through a pointer?", [".", "->", "::", "&"], 1, "ptr->member is shorthand for (*ptr).member."),
        q(1, "std::vector is best described as?", ["A fixed-size array", "A dynamic array", "A linked list", "A hash table"], 1, "vector is a resizable contiguous array."),
        q(1, "Which header is needed for std::cout?", ["<stdio.h>", "<iostream>", "<string>", "<cstdlib>"], 1, "std::cout is declared in <iostream>."),
        q(2, "How does a reference differ from a pointer?", ["References can be null", "References cannot be reseated or null", "References use more memory", "No difference"], 1, "A reference is bound at initialization and always refers to a valid object."),
        q(2, "What does RAII mean?", ["Run-time allocation of instances", "Resources are tied to object lifetime", "Reference-aware inline initialisation", "Random access iterator interface"], 1, "Acquire in the constructor and release in the destructor so cleanup is automatic."),
        q(2, "What does const int* p mean?", ["p cannot be reassigned", "The int cannot be modified through p", "p is null", "p is a reference"], 1, "It is a pointer to const int; p may point elsewhere but *p is read-only."),
        q(3, "What does std::move do?", ["Copies an object", "Casts to an rvalue so it can be moved from", "Deletes an object", "Swaps two objects"], 1, "std::move itself moves nothing; it enables move constructors/assignment."),
        q(3, "When is a virtual destructor required?", ["Never", "When deleting a derived object through a base pointer", "When using templates", "For static classes"], 1, "Without it, deleting via a base pointer is undefined behaviour."),
        q(3, "What does std::unique_ptr model?", ["Shared ownership", "Exclusive ownership", "Weak reference", "Garbage collection"], 1, "Exactly one unique_ptr owns the object and it is deleted when that owner dies."),
    ],
    "C": [
        q(1, "Which header declares printf?", ["<stdlib.h>", "<stdio.h>", "<string.h>", "<math.h>"], 1, "printf is in <stdio.h>."),
        q(1, "At which index does a C array start?", ["0", "1", "-1", "Depends on type"], 0, "Arrays are zero-indexed."),
        q(1, "What is the size of char in C?", ["1 byte", "2 bytes", "4 bytes", "Implementation defined"], 0, "sizeof(char) is defined to be 1."),
        q(2, "What does malloc return?", ["int*", "void*", "char*", "bool"], 1, "malloc returns a generic void* pointer (or NULL on failure)."),
        q(2, "What happens if malloc'd memory is never freed?", ["Nothing", "A memory leak", "A compile error", "Automatic cleanup at once"], 1, "The memory stays allocated until the process ends."),
        q(2, "What does *p = 1; do when p is NULL?", ["Sets address 0", "Undefined behaviour", "Allocates memory", "Returns an error code"], 1, "Dereferencing a null pointer is undefined behaviour and usually crashes."),
        q(3, "What does sizeof(arr) / sizeof(arr[0]) give for a true array?", ["Its byte size", "Its number of elements", "Its last index", "A pointer"], 1, "Total bytes divided by element bytes gives the element count (not valid on decayed pointers)."),
        q(3, "Why is strcpy considered dangerous?", ["It is slow", "It does not check destination size", "It returns void", "It frees memory"], 1, "It can overflow the destination buffer."),
        q(3, "What is the risk of modifying a string literal via char *s = \"abc\"?", ["None", "Undefined behaviour", "Compile error always", "It resizes"], 1, "String literals may live in read-only memory."),
    ],
    "SQL": [
        q(1, "Which clause filters rows before grouping?", ["HAVING", "WHERE", "ORDER BY", "LIMIT"], 1, "WHERE filters individual rows; HAVING filters groups."),
        q(1, "Which keyword removes duplicate rows from results?", ["UNIQUE", "DISTINCT", "ONLY", "SINGLE"], 1, "SELECT DISTINCT returns unique rows."),
        q(1, "A primary key guarantees what?", ["Sorted data", "Unique and non-null values", "Fast writes", "Foreign links"], 1, "A primary key uniquely identifies each row and cannot be NULL."),
        q(2, "What does INNER JOIN return?", ["All rows from the left table", "Rows with matches in both tables", "All rows from both tables", "Rows without matches"], 1, "Only rows satisfying the join condition on both sides."),
        q(2, "How does HAVING differ from WHERE?", ["It filters after aggregation", "It filters before reading", "It sorts results", "It is a join"], 0, "HAVING applies conditions to aggregated groups."),
        q(2, "How does COUNT(column) treat NULLs?", ["Counts them", "Ignores them", "Errors", "Treats as zero rows"], 1, "COUNT(column) counts non-NULL values; COUNT(*) counts rows."),
        q(3, "What is the trade-off of adding an index?", ["Faster reads, slower writes and more storage", "Faster writes only", "No trade-off", "Slower reads"], 0, "Indexes speed lookups but must be maintained on every write."),
        q(3, "What does the I in ACID (Isolation) guarantee?", ["Data is encrypted", "Concurrent transactions do not interfere", "Rows are indexed", "Backups exist"], 1, "Isolation makes concurrent transactions behave as if run serially (to a chosen level)."),
        q(3, "What does ROW_NUMBER() OVER (PARTITION BY dept ORDER BY salary DESC) do?", ["Numbers all rows globally", "Numbers rows within each dept by salary", "Deletes duplicates", "Sums salaries"], 1, "Window functions compute per-partition values without collapsing rows."),
    ],
    "React": [
        q(1, "What is JSX?", ["A database", "A syntax extension that looks like HTML in JavaScript", "A CSS preprocessor", "A build tool"], 1, "JSX is compiled to React.createElement calls."),
        q(1, "How do you update component state in a function component?", ["Assign to the variable", "Call the setter from useState", "Edit props", "Use document.write"], 1, "State is updated via the setter returned by useState."),
        q(1, "Props are...", ["Mutable internal data", "Read-only inputs passed from a parent", "Global variables", "CSS classes"], 1, "A component must never modify its props."),
        q(2, "When does useEffect(fn, []) run?", ["Every render", "After the first render only", "Before render", "Never"], 1, "An empty dependency array runs the effect once after mount."),
        q(2, "Why do list items need a stable key?", ["For styling", "So React can identify items between renders", "To sort them", "It is optional and unused"], 1, "Keys let reconciliation match items and preserve their state."),
        q(2, "What does 'lifting state up' mean?", ["Moving state to the nearest common parent", "Using Redux only", "Hiding state", "Moving state to CSS"], 0, "Shared state lives in a common ancestor and flows down as props."),
        q(3, "What is useMemo for?", ["Fetching data", "Caching an expensive computed value between renders", "Creating refs", "Routing"], 1, "It recomputes only when dependencies change."),
        q(3, "Why should you not mutate state directly?", ["It is slower", "React may not detect the change and re-render", "It throws always", "It deletes props"], 1, "React relies on new references to detect updates."),
        q(3, "What does useCallback return?", ["A memoized function", "A promise", "A DOM node", "A reducer"], 0, "It returns a function whose identity is stable until dependencies change."),
    ],
    "HTML": [
        q(1, "Which tag makes the largest heading?", ["<h6>", "<h1>", "<head>", "<title>"], 1, "<h1> is the top-level heading."),
        q(1, "Which attribute gives an image alternative text?", ["title", "alt", "src", "name"], 1, "alt is read by screen readers and shown if the image fails."),
        q(1, "Which tag creates a hyperlink?", ["<link>", "<a>", "<href>", "<url>"], 1, "The anchor element <a href=...> creates links."),
        q(2, "What does <label for=\"x\"> do?", ["Styles input", "Associates the label with the input id=x", "Validates input", "Hides input"], 1, "It improves accessibility and enlarges the click target."),
        q(2, "Which element is semantic for a block of navigation links?", ["<div>", "<nav>", "<span>", "<section>"], 1, "<nav> communicates purpose to assistive technology."),
        q(2, "What is <!DOCTYPE html> for?", ["Loads CSS", "Triggers standards mode rendering", "Declares a script", "Sets encoding"], 1, "It prevents quirks mode in browsers."),
        q(3, "What does the defer attribute on <script> do?", ["Blocks parsing", "Runs after parsing, in order", "Runs never", "Runs before the head"], 1, "Deferred scripts download in parallel and execute after the document is parsed."),
        q(3, "Why add rel=\"noopener\" to target=\"_blank\" links?", ["Speed", "Stops the new page accessing window.opener", "SEO", "Styling"], 1, "It prevents reverse tabnabbing."),
        q(3, "What does aria-label provide?", ["A visual label", "An accessible name for assistive tech", "A tooltip only", "A CSS class"], 1, "It names elements that have no visible text."),
    ],
    "CSS": [
        q(1, "Which property changes text colour?", ["font-color", "color", "text-style", "foreground"], 1, "color sets the foreground text colour."),
        q(1, "Order of the box model from inside to outside?", ["margin, border, padding, content", "content, padding, border, margin", "content, border, padding, margin", "padding, content, margin, border"], 1, "Content, then padding, then border, then margin."),
        q(1, "Which selector targets class 'card'?", ["#card", ".card", "card", "*card"], 1, "Class selectors start with a dot."),
        q(2, "What does display:flex with justify-content:center do?", ["Centers items along the main axis", "Hides items", "Stacks vertically always", "Adds borders"], 0, "justify-content aligns along the main axis of the flex container."),
        q(2, "Which has the highest specificity?", ["Element selector", "Class selector", "ID selector", "Universal selector"], 2, "ID selectors outrank classes and elements (inline styles outrank all)."),
        q(2, "An absolutely positioned element is placed relative to?", ["The viewport always", "Its nearest positioned ancestor", "Its parent always", "The body always"], 1, "It uses the nearest ancestor with position other than static."),
        q(3, "What does box-sizing: border-box change?", ["Width includes padding and border", "Removes margins", "Adds shadows", "Centers boxes"], 0, "The declared width covers content, padding and border."),
        q(3, "What does the fr unit mean in CSS Grid?", ["Fixed pixels", "A fraction of the available space", "Frame rate", "Font ratio"], 1, "1fr shares leftover free space proportionally."),
        q(3, "z-index has effect on which elements?", ["Only static elements", "Positioned elements and flex/grid items", "Only text", "Only images"], 1, "z-index requires a positioned element or a flex/grid item."),
    ],
    "Git": [
        q(1, "Which command stages changes?", ["git save", "git add", "git push", "git stage-all"], 1, "git add moves changes to the staging area."),
        q(1, "Which command records staged changes?", ["git commit", "git log", "git clone", "git fetch"], 0, "git commit stores a snapshot of the staging area."),
        q(1, "Which command shows modified and staged files?", ["git diff --stat", "git status", "git show", "git blame"], 1, "git status summarises working tree state."),
        q(2, "git pull is equivalent to?", ["git fetch + git merge", "git push + git fetch", "git clone", "git stash pop"], 0, "pull fetches remote commits then merges (or rebases) them."),
        q(2, "What does git stash do?", ["Deletes changes", "Shelves uncommitted changes temporarily", "Pushes to remote", "Creates a tag"], 1, "Stash saves local modifications so you can switch tasks."),
        q(2, "How do you finish resolving a merge conflict?", ["Delete the repo", "Edit files, git add, then commit", "git push --force", "git reset only"], 1, "Resolve markers, stage the files and complete the merge commit."),
        q(3, "What does rebasing do compared with merging?", ["Creates a merge commit", "Replays commits onto another base for linear history", "Deletes branches", "Pushes commits"], 1, "Rebase rewrites commits on top of a new base."),
        q(3, "What does git reset --hard HEAD~1 do?", ["Keeps changes staged", "Discards the last commit and working changes", "Creates a branch", "Reverts safely with a new commit"], 1, "A hard reset moves the branch back and overwrites the working tree."),
        q(3, "What does git cherry-pick <sha> do?", ["Deletes a commit", "Applies that commit onto the current branch", "Renames a branch", "Squashes history"], 1, "It copies a single commit's changes to the current branch."),
    ],
    "Docker": [
        q(1, "How is a container related to an image?", ["Container is a running instance of an image", "They are the same file", "Image is a running container", "Container is a VM disk"], 0, "An image is the template; a container is a running instance."),
        q(1, "Which command lists running containers?", ["docker images", "docker ps", "docker run -l", "docker list"], 1, "docker ps shows running containers (-a for all)."),
        q(1, "What is a Dockerfile?", ["A log file", "A text file of build instructions", "A running container", "A registry"], 1, "It describes how to build an image."),
        q(2, "What are volumes used for?", ["Faster CPU", "Persisting data outside the container lifecycle", "Networking", "Image tagging"], 1, "Volumes keep data after a container is removed."),
        q(2, "What does the EXPOSE instruction do?", ["Publishes the port to the host", "Documents the port the app listens on", "Opens the firewall", "Encrypts traffic"], 1, "EXPOSE is metadata; use -p to publish a port."),
        q(2, "What is docker compose used for?", ["Building kernels", "Defining and running multi-container apps", "Monitoring", "Pushing to cloud"], 1, "A YAML file describes services, networks and volumes."),
        q(3, "What do multi-stage builds achieve?", ["Parallel containers", "Smaller final images", "Faster pulls only", "Auto scaling"], 1, "Build tools stay in early stages; only artifacts are copied to the final image."),
        q(3, "For better layer caching, steps that change rarely should be...", ["Last", "Earlier in the Dockerfile", "Removed", "In a volume"], 1, "Docker reuses cached layers until a layer changes; later layers rebuild."),
        q(3, "Why avoid running containers as root?", ["It is slower", "It increases the impact of a compromise", "Docker forbids it", "It uses more memory"], 1, "Least privilege reduces the attack surface."),
    ],
    "Machine Learning": [
        q(1, "Supervised learning requires?", ["Labeled training data", "No data", "Only images", "A GPU"], 0, "It learns a mapping from inputs to known labels."),
        q(1, "What is overfitting?", ["Model too simple", "Model memorises training noise and generalises poorly", "Slow training", "Missing data"], 1, "High training score but low score on new data."),
        q(1, "Why split data into train and test sets?", ["To save memory", "To estimate performance on unseen data", "To shuffle", "To clean data"], 1, "The test set simulates new data."),
        q(2, "Precision is defined as?", ["TP / (TP + FN)", "TP / (TP + FP)", "TN / (TN + FP)", "(TP + TN) / total"], 1, "Of all predicted positives, how many were correct."),
        q(2, "What does regularisation do?", ["Adds data", "Penalises complexity to reduce overfitting", "Speeds training", "Normalises labels"], 1, "L1/L2 penalties discourage large weights."),
        q(2, "Why use k-fold cross-validation?", ["Faster training", "More reliable performance estimate across splits", "To remove outliers", "To balance classes"], 1, "Each fold takes a turn as validation data."),
        q(3, "Why can accuracy be misleading on imbalanced classes?", ["It cannot be computed", "Predicting the majority class scores high", "It ignores labels", "It needs GPUs"], 1, "Use precision/recall/F1 or PR-AUC instead."),
        q(3, "What can happen if the learning rate is too high?", ["Always converge faster", "Training may overshoot or diverge", "Overfitting disappears", "Nothing"], 1, "Large steps can bounce around or blow up the loss."),
        q(3, "What is data leakage?", ["Losing data files", "Test information influencing training", "Slow loading", "Duplicate rows only"], 1, "Leakage inflates evaluation results that fail in production."),
    ],
    "AWS": [
        q(1, "What is Amazon S3?", ["Object storage", "A relational database", "A CDN", "A VPN"], 0, "S3 stores objects in buckets."),
        q(1, "What is EC2?", ["Virtual servers in the cloud", "A DNS service", "A queue", "A data warehouse"], 0, "EC2 provides resizable compute instances."),
        q(1, "What does IAM manage?", ["Billing only", "Users, roles and permissions", "Networking", "Backups"], 1, "Identity and Access Management controls who can do what."),
        q(2, "What does least privilege mean?", ["Grant all admin rights", "Grant only the permissions needed", "Share credentials", "Disable MFA"], 1, "Minimise permissions to reduce blast radius."),
        q(2, "What is Amazon RDS?", ["Managed relational databases", "Object storage", "Serverless compute", "A queue"], 0, "RDS handles patching, backups and failover for relational engines."),
        q(2, "What triggers AWS Lambda functions?", ["Only HTTP", "Events such as uploads, queues and schedules", "Only cron", "Manual SSH"], 1, "Lambda runs code in response to many event sources."),
        q(3, "What does a Multi-AZ deployment provide?", ["Lower cost", "Higher availability through failover", "More storage", "Faster CPUs"], 1, "A standby in another Availability Zone takes over on failure."),
        q(3, "Security groups are...", ["Stateless ACLs", "Stateful virtual firewalls for instances", "IAM policies", "DNS records"], 1, "Return traffic for allowed connections is automatically allowed."),
        q(3, "What does Amazon CloudFront do?", ["Hosts databases", "Caches content at edge locations (CDN)", "Runs containers", "Manages keys"], 1, "It lowers latency by serving content close to users."),
    ],
}

CATEGORY_BANK: Dict[str, List[Dict[str, Any]]] = {
    "Programming Languages": [
        q(1, "What is a variable?", ["A named storage location for a value", "A type of loop", "A compiler flag", "A file format"], 0, "Variables bind a name to a value in memory."),
        q(1, "What must every recursive function have?", ["A base case", "A global variable", "A loop", "A class"], 0, "Without a base case recursion never terminates."),
        q(1, "Which data structure is LIFO?", ["Queue", "Stack", "Heap", "Graph"], 1, "A stack pops the most recently pushed item first."),
        q(2, "What is the time complexity of binary search on a sorted array?", ["O(n)", "O(log n)", "O(n log n)", "O(1)"], 1, "Each step halves the search space."),
        q(2, "A compiler differs from an interpreter because it...", ["Translates the whole program before execution", "Runs line by line only", "Needs no source", "Only checks types"], 0, "Compilers translate ahead of time; interpreters execute incrementally."),
        q(2, "What is polymorphism?", ["One interface, many implementations", "Copying objects", "Hiding data", "Looping"], 0, "Different types respond to the same call in their own way."),
    ],
    "Databases": [
        q(1, "What is a primary key?", ["A column that uniquely identifies each row", "A backup", "A view", "A trigger"], 0, "It is unique and non-null."),
        q(1, "Which is a document-oriented NoSQL database?", ["MongoDB", "MySQL", "PostgreSQL", "SQLite"], 0, "MongoDB stores JSON-like documents."),
        q(1, "What does a foreign key do?", ["Links rows to another table's key", "Encrypts data", "Sorts rows", "Deletes tables"], 0, "It enforces referential integrity."),
        q(2, "Normalisation primarily reduces...", ["Redundancy and update anomalies", "Query results", "Security", "Table count to one"], 0, "Splitting data avoids duplicated facts."),
        q(2, "Atomicity in ACID means a transaction is...", ["All-or-nothing", "Always fast", "Read-only", "Cached"], 0, "Either every step commits or none do."),
        q(2, "Why add an index on a frequently filtered column?", ["Faster lookups", "Smaller table", "Better encryption", "Fewer columns"], 0, "Indexes let the engine avoid full scans."),
    ],
    "DevOps & Cloud": [
        q(1, "What does CI stand for?", ["Continuous Integration", "Central Infrastructure", "Code Inspection", "Cloud Instance"], 0, "Code is merged and tested frequently and automatically."),
        q(1, "Infrastructure as Code means...", ["Managing infrastructure through versioned config files", "Writing apps in assembly", "Manual console clicks", "Paper diagrams"], 0, "Tools like Terraform describe infrastructure declaratively."),
        q(1, "Containers differ from VMs because they...", ["Share the host kernel", "Include a full OS each", "Need hypervisors only", "Cannot be isolated"], 0, "Containers are lighter because they share the kernel."),
        q(2, "A blue-green deployment...", ["Runs two environments and switches traffic", "Deploys only at night", "Uses two databases", "Skips testing"], 0, "It enables fast rollback by flipping traffic back."),
        q(2, "Horizontal scaling means...", ["Adding more instances", "Adding RAM to one server", "Reducing traffic", "Changing the language"], 0, "Scale out by adding machines."),
        q(2, "Why collect metrics and logs?", ["Observe and debug system behaviour", "Increase latency", "Replace tests", "Reduce storage"], 0, "Observability supports incident response and capacity planning."),
    ],
    "Backend Frameworks": [
        q(1, "In REST, which HTTP method reads data?", ["GET", "POST", "DELETE", "PATCH"], 0, "GET retrieves a resource without side effects."),
        q(1, "What does HTTP status 404 mean?", ["Not found", "Server error", "Unauthorised", "Created"], 0, "The requested resource does not exist."),
        q(1, "What is middleware?", ["Code that runs in the request/response pipeline", "A database", "A UI library", "A compiler"], 0, "Used for auth, logging, CORS and similar concerns."),
        q(2, "An idempotent operation...", ["Has the same effect when repeated", "Always fails twice", "Is slower", "Cannot be retried"], 0, "PUT and DELETE are designed to be idempotent."),
        q(2, "What does an ORM do?", ["Maps objects to database tables", "Compiles SQL", "Hosts servers", "Handles CSS"], 0, "It lets you work with tables as classes."),
        q(2, "Why are JWTs often called stateless?", ["The server needs no session store to verify them", "They never expire", "They are not signed", "They contain passwords"], 0, "Claims and signature are carried in the token."),
    ],
    "Frontend Frameworks": [
        q(1, "What is a component?", ["A reusable piece of UI", "A database table", "A server", "A CSS file"], 0, "Components encapsulate markup, state and behaviour."),
        q(1, "What is a single-page application?", ["An app that updates the page without full reloads", "A one-file website", "A static page", "A PDF"], 0, "Navigation happens client-side."),
        q(1, "What is the virtual DOM?", ["An in-memory representation used to compute minimal updates", "A browser plugin", "A database", "A CSS engine"], 0, "Diffing reduces real DOM operations."),
        q(2, "A benefit of server-side rendering is...", ["Faster first paint and better SEO", "No JavaScript ever", "Smaller servers", "No caching"], 0, "HTML arrives pre-rendered."),
        q(2, "Why use lazy loading for routes?", ["Smaller initial bundle", "More requests", "Weaker security", "Slower paint"], 0, "Code is fetched only when needed."),
        q(2, "Why centralise shared state?", ["Predictable data flow between components", "Fewer files", "Faster CSS", "To avoid props entirely"], 0, "Single source of truth reduces inconsistencies."),
    ],
    "Data Science": [
        q(1, "Which measure is more robust to outliers?", ["Median", "Mean", "Range", "Sum"], 0, "Extreme values move the mean more than the median."),
        q(1, "A DataFrame is...", ["A tabular data structure with labelled columns", "A chart type", "A neural network", "A file system"], 0, "Used by pandas and R."),
        q(1, "Correlation between two variables implies...", ["Not necessarily causation", "Causation", "Independence", "Identical values"], 0, "Confounders can create correlation."),
        q(2, "What does a p-value indicate?", ["How surprising the data is under the null hypothesis", "Probability the hypothesis is true", "Effect size", "Sample size"], 0, "It is a probability under the null, not of the hypothesis."),
        q(2, "Standardisation (z-score) transforms data to...", ["Mean 0 and standard deviation 1", "Range 0 to 1", "Integers", "Categories"], 0, "z = (x - mean) / std."),
        q(2, "Why visualise data before modelling?", ["Spot outliers, patterns and errors", "To increase rows", "To avoid statistics", "Only for reports"], 0, "Exploration prevents wrong assumptions."),
    ],
    "Testing": [
        q(1, "A unit test checks...", ["A small piece of code in isolation", "The entire system", "Network speed", "UI colours"], 0, "Fast, focused tests on one unit."),
        q(1, "What is regression testing?", ["Re-testing after changes to catch new breakages", "Testing only new features", "Load testing", "Manual exploration"], 0, "Ensures old behaviour still works."),
        q(1, "What does an assertion do?", ["Verifies an expected condition", "Deletes tests", "Logs only", "Starts a server"], 0, "A failed assertion fails the test."),
        q(2, "The test pyramid suggests...", ["Many unit tests, fewer end-to-end tests", "Only E2E tests", "Equal numbers of each", "No unit tests"], 0, "Lower-level tests are cheaper and faster."),
        q(2, "A mock is used to...", ["Replace a dependency with a controllable fake", "Speed up CPUs", "Format code", "Deploy"], 0, "It isolates the unit under test."),
        q(2, "What is a flaky test?", ["One that passes and fails without code changes", "A slow test", "A deleted test", "A long test name"], 0, "Often caused by timing, shared state or network."),
    ],
    "Architecture": [
        q(1, "What is a load balancer for?", ["Distributing traffic across servers", "Compiling code", "Storing files", "Encrypting disks"], 0, "It improves availability and throughput."),
        q(1, "A cache is used to...", ["Serve frequently used data faster", "Delete old data", "Compile queries", "Store passwords"], 0, "It trades memory for lower latency."),
        q(1, "Monolith vs microservices: microservices are...", ["Independently deployable services", "A single codebase process", "Only for mobile", "Always faster"], 0, "They add flexibility and operational complexity."),
        q(2, "The CAP theorem says a distributed store cannot guarantee all of...", ["Consistency, availability and partition tolerance", "Speed, size, cost", "Security, privacy, trust", "Reads, writes, deletes"], 0, "Under a partition you must trade consistency against availability."),
        q(2, "A message queue helps by...", ["Decoupling producers from consumers", "Encrypting data", "Rendering UI", "Sorting tables"], 0, "Work can be buffered and processed asynchronously."),
        q(2, "The Single Responsibility Principle states a class should...", ["Have one reason to change", "Have one method", "Be final", "Be static"], 0, "Cohesive responsibilities make code easier to change."),
    ],
    "Professional Skills": [
        q(1, "What does the STAR method structure?", ["Situation, Task, Action, Result", "Skill, Team, Aim, Review", "Start, Test, Adapt, Repeat", "Scope, Time, Ask, Respond"], 0, "A reliable format for behavioural interview answers."),
        q(1, "A teammate will miss a deadline. Best first step?", ["Talk to them to understand blockers", "Report them immediately", "Do their work silently", "Ignore it"], 0, "Early, direct conversation surfaces problems and options."),
        q(1, "Active listening means...", ["Fully attending and confirming understanding", "Planning your reply while they talk", "Taking notes only", "Interrupting to help"], 0, "Paraphrase and ask questions to confirm understanding."),
        q(2, "Which helps prioritise tasks?", ["Urgent vs important matrix", "Alphabetical order", "Longest first", "Random choice"], 0, "Focus on important work before merely urgent work."),
        q(2, "Good feedback is...", ["Specific, timely and actionable", "General and delayed", "Only positive", "Public criticism"], 0, "It describes behaviour and impact and suggests next steps."),
        q(2, "Two stakeholders disagree on scope. You should...", ["Clarify goals and facilitate a trade-off decision", "Pick your favourite", "Avoid both", "Build everything"], 0, "Align on outcomes, then negotiate constraints openly."),
    ],
}

LEVEL_NAMES = {1: "Foundations", 2: "Intermediate", 3: "Advanced", 4: "Boss Round"}
LEVEL_XP = {1: 50, 2: 100, 3: 175, 4: 300}
LEVEL_TARGET_PROFICIENCY = {1: 0.45, 2: 0.65, 3: 0.80, 4: 0.90}
BOSS_TIME_SECONDS = 240
PASS_MARK = 0.7

# Official / well-known learning resources. Anything not listed falls back to a GeeksforGeeks + roadmap search link.
RESOURCES: Dict[str, List[Dict[str, str]]] = {
    "Python": [("Official Python tutorial", "https://docs.python.org/3/tutorial/"), ("roadmap.sh Python", "https://roadmap.sh/python")],
    "Java": [("Oracle Java tutorials", "https://docs.oracle.com/javase/tutorial/"), ("roadmap.sh Java", "https://roadmap.sh/java")],
    "JavaScript": [("MDN JavaScript guide", "https://developer.mozilla.org/en-US/docs/Learn/JavaScript"), ("roadmap.sh JavaScript", "https://roadmap.sh/javascript")],
    "TypeScript": [("TypeScript handbook", "https://www.typescriptlang.org/docs/handbook/intro.html")],
    "C++": [("cppreference", "https://en.cppreference.com/w/cpp"), ("roadmap.sh C++", "https://roadmap.sh/cpp")],
    "C": [("cppreference (C)", "https://en.cppreference.com/w/c")],
    "SQL": [("PostgreSQL tutorial", "https://www.postgresql.org/docs/current/tutorial.html"), ("roadmap.sh SQL", "https://roadmap.sh/sql")],
    "React": [("react.dev Learn", "https://react.dev/learn"), ("roadmap.sh React", "https://roadmap.sh/react")],
    "HTML": [("MDN HTML", "https://developer.mozilla.org/en-US/docs/Learn/HTML")],
    "CSS": [("MDN CSS", "https://developer.mozilla.org/en-US/docs/Learn/CSS")],
    "Git": [("Pro Git book", "https://git-scm.com/book/en/v2")],
    "Docker": [("Docker get started", "https://docs.docker.com/get-started/"), ("roadmap.sh Docker", "https://roadmap.sh/docker")],
    "Kubernetes": [("Kubernetes tutorials", "https://kubernetes.io/docs/tutorials/"), ("roadmap.sh Kubernetes", "https://roadmap.sh/kubernetes")],
    "AWS": [("AWS getting started", "https://aws.amazon.com/getting-started/")],
    "Machine Learning": [("scikit-learn user guide", "https://scikit-learn.org/stable/user_guide.html")],
    "Node.js": [("Node.js learn", "https://nodejs.org/en/learn")],
    "FastAPI": [("FastAPI tutorial", "https://fastapi.tiangolo.com/tutorial/")],
    "Django": [("Django tutorial", "https://docs.djangoproject.com/en/stable/intro/tutorial01/")],
    "PyTorch": [("PyTorch tutorials", "https://pytorch.org/tutorials/")],
    "TensorFlow": [("TensorFlow tutorials", "https://www.tensorflow.org/tutorials")],
    "Pandas": [("pandas getting started", "https://pandas.pydata.org/docs/getting_started/index.html")],
    "Linux": [("roadmap.sh Linux", "https://roadmap.sh/linux")],
    "Spring Boot": [("Spring guides", "https://spring.io/guides")],
}


def resources_for(skill: str) -> List[Dict[str, str]]:
    out = [{"title": t, "url": u, "kind": "official"} for t, u in RESOURCES.get(skill, [])]
    q_ = skill.replace(" ", "+")
    out.append({"title": f"GeeksforGeeks: {skill} tutorials", "url": f"https://www.google.com/search?q=site:geeksforgeeks.org+{q_}+tutorial", "kind": "geeksforgeeks"})
    out.append({"title": f"Practice problems: {skill}", "url": f"https://www.google.com/search?q=site:geeksforgeeks.org+{q_}+practice+questions", "kind": "practice"})
    return out


_SKILL_BANK_LOWER = {k.lower(): (k, v) for k, v in SKILL_BANK.items()}
_CATEGORY_BANK_LOWER = {k.lower(): (k, v) for k, v in CATEGORY_BANK.items()}


def bank_for(skill: str, category: str) -> Dict[str, Any]:
    """Return {'source': 'skill'|'category', 'label': ..., 'questions': [...]} for a skill."""
    match = _SKILL_BANK_LOWER.get(skill.lower())
    if match:
        key, qs = match
        return {"source": "skill", "label": key, "questions": qs}
    cat_match = _CATEGORY_BANK_LOWER.get((category or "").lower())
    if cat_match:
        ckey, qs = cat_match
        return {"source": "category", "label": ckey, "questions": qs}
    default_key = "Professional Skills" if (category or "") == "Professional Skills" else "Programming Languages"
    return {"source": "category", "label": default_key, "questions": CATEGORY_BANK[default_key]}


def top_level(bank: Dict[str, Any]) -> int:
    return max(x["level"] for x in bank["questions"])


def max_level(bank: Dict[str, Any]) -> int:
    """Total number of playable levels including the Boss Round."""
    return top_level(bank) + 1


def level_questions(bank: Dict[str, Any], level: int) -> List[Dict[str, Any]]:
    """Questions for a level. Ids are stable (label:index). Levels above the top level form the Boss Round
    which re-mixes the hardest questions of the bank."""
    top = top_level(bank)
    qs = list(enumerate(bank["questions"]))
    if level <= top:
        picked = [(i, x) for i, x in qs if x["level"] == level]
    else:
        picked = [(i, x) for i, x in qs if x["level"] >= max(1, top - 1)]
    return [{"id": f"{bank['label']}:{i}", **x} for i, x in picked]


def level_name(bank: Dict[str, Any], level: int) -> str:
    return "Boss Round" if level > top_level(bank) else LEVEL_NAMES.get(level, f"Level {level}")
