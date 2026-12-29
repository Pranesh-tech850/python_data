
import pandas as pd

from collections import defaultdict, deque

from features_v3 import (
    get_ancestors,
    name_similarity
)


# 1. Recover missing ancestor details
def recover_ancestors(person, person_lookup):

    ancestors = list(get_ancestors(person))

    current = person

    for level in range(1, len(ancestors)):

        father_id = current.get("visible_father_id")

        if pd.isna(father_id):
            break

        father = person_lookup.get(father_id)

        if father is None:
            break

        # Only use existing same-tree connections
        if father["tree_id"] != current["tree_id"]:
            break

        name, year = ancestors[level]

        # Recover missing name
        if pd.isna(name) or not str(name).strip():
            name = father["name"]

        # Recover missing birth year
        if pd.isna(year):
            year = father["birth_year"]

        ancestors[level] = (name, year)

        current = father

    return ancestors


# 2. Check possible ancestor identity
def possible_match(record1, record2):

    name1, year1 = record1
    name2, year2 = record2

    if any(pd.isna(value) for value in [
        name1, year1, name2, year2
    ]):
        return False

    name_score = name_similarity(name1, name2)

    year_difference = abs(
        float(year1) - float(year2)
    )

    return (
        name_score >= 0.80
        and year_difference <= 2
    )


# 3. Add bidirectional relationship edges
def add_edge(graph, child, father):

    graph[child].append(
        (father, "father")
    )

    graph[father].append(
        (child, "son")
    )


# 4. BFS shortest path
def bfs(graph, start, target):

    queue = deque([
        (start, [start], [])
    ])

    visited = {start}

    while queue:

        current, persons, relations = queue.popleft()

        if current == target:
            return persons, relations

        for neighbor, relation in graph[current]:

            if neighbor not in visited:

                visited.add(neighbor)

                queue.append((
                    neighbor,
                    persons + [neighbor],
                    relations + [relation]
                ))

    return None, None


# 5. Convert path into relationship name
def relationship_name(relations):

    up = relations.count("father")
    down = relations.count("son")

    if down == 0:

        names = {
            1: "Father",
            2: "Grandfather",
            3: "Great-grandfather"
        }

        return names.get(up, "Ancestor")

    if up == 0:

        names = {
            1: "Son",
            2: "Grandson",
            3: "Great-grandson"
        }

        return names.get(down, "Descendant")

    if up == 1 and down == 1:
        return "Brother"

    if up == 2 and down == 1:
        return "Uncle"

    if up == 1 and down == 2:
        return "Nephew"

    if up == 3 and down == 1:
        return "Granduncle"

    if up == 1 and down == 3:
        return "Grandnephew"

    degree = min(up, down) - 1

    removed = abs(up - down)

    cousin_names = {
        1: "First cousin",
        2: "Second cousin",
        3: "Third cousin"
    }

    relationship = cousin_names.get(
        degree,
        f"Cousin degree {degree}"
    )

    if removed == 1:
        relationship += " once removed"

    elif removed == 2:
        relationship += " twice removed"

    elif removed > 2:
        relationship += f" {removed} times removed"

    return relationship


# 6. Handle insufficient evidence
def unknown_relationship(
    user,
    candidate,
    reason="Insufficient relationship evidence."
):

    return {

        "relationship": "Unknown",

        "path": "Not established",

        "persons": (
            f"{user['name']} -> "
            f"{candidate['name']}"
        ),

        "depth": None,

        "path_status": "Incomplete",

        "explanation": reason
    }


# 7. Dynamic relationship discovery
def discover_relationship(
    user,
    candidate,
    person_lookup=None
):

    if person_lookup is None:
        person_lookup = {}

    # Recover missing ancestor details
    ancestors1 = recover_ancestors(
        user,
        person_lookup
    )

    ancestors2 = recover_ancestors(
        candidate,
        person_lookup
    )

    matches = []

    # Find possible shared ancestors
    for i, record1 in enumerate(ancestors1):

        for j, record2 in enumerate(ancestors2):

            if i == 0 and j == 0:
                continue

            if possible_match(record1, record2):
                matches.append((i, j))

    if not matches:

        return unknown_relationship(
            user,
            candidate,
            "No sufficiently matching ancestor found."
        )

    # Find nearest possible shared ancestor
    matches.sort(
        key=lambda match: sum(match)
    )

    i, j = matches[0]

    # Avoid ambiguous matches
    if len(matches) > 1:

        if sum(matches[0]) == sum(matches[1]):

            return unknown_relationship(
                user,
                candidate,
                "Multiple possible ancestor matches found."
            )

    # Validate ancestor names before graph creation
    required_ancestors = (
        ancestors1[:i + 1]
        + ancestors2[:j + 1]
    )

    for name, year in required_ancestors:

        if pd.isna(name) or not str(name).strip():

            return unknown_relationship(
                user,
                candidate,
                "Some ancestor names are unavailable. "
                "A complete relationship path cannot "
                "be established."
            )

    graph = defaultdict(list)

    labels = {}

    # Build temporary ancestor chains
    for prefix, ancestors, limit in [
        ("A", ancestors1, i),
        ("B", ancestors2, j)
    ]:

        for level in range(limit + 1):

            node = f"{prefix}{level}"

            name = ancestors[level][0]

            labels[node] = str(name)

            if level > 0:

                add_edge(
                    graph,
                    f"{prefix}{level - 1}",
                    node
                )

    # Merge possible common ancestor
    source = f"B{j}"

    destination = f"A{i}"

    for node in list(graph.keys()):

        graph[node] = [

            (
                destination
                if neighbor == source
                else neighbor,

                relation
            )

            for neighbor, relation in graph[node]
        ]

    graph[destination].extend(
        graph.pop(source, [])
    )

    # Preserve candidate name for direct ancestors
    if j == 0:
        labels[destination] = str(candidate["name"])

    start = "A0"

    target = (
        destination if j == 0 else "B0"
    )

    # Execute BFS
    persons, relations = bfs(
        graph,
        start,
        target
    )

    if persons is None or not relations:

        return unknown_relationship(
            user,
            candidate,
            "No complete relationship path found."
        )

    person_names = [
        labels[node]
        for node in persons
    ]

    relationship = relationship_name(
        relations
    )

    explanations = []

    for index, relation in enumerate(relations):

        explanations.append(

            f"{person_names[index + 1]} "
            f"may be the {relation} of "
            f"{person_names[index]}."
        )

    return {

        "relationship": relationship,

        "path": " -> ".join(relations),

        "persons": " -> ".join(person_names),

        "depth": len(relations),

        "path_status": "Complete (inferred)",

        "explanation": "\n".join(explanations)
    }
