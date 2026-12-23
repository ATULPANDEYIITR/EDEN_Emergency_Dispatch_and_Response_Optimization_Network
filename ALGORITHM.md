# EDEN dispatch optimization algorithm

## Scope

The Python planner assigns each response unit to at most one incident in a planning run. A response unit is eligible only when it is marked available and has every capability required by the incident. Travel time is estimated using great-circle distance, the scenario's average unit speed, and its preparation time.

This algorithm optimizes a single batch of assignments. It does not calculate road routes, predict traffic, model shift changes, or schedule unit return-to-service over time.

## Objective hierarchy

The planner solves each priority tier independently, in this order:

1. P1 incidents.
2. P2 incidents.
3. P3 incidents.
4. P4 incidents.

A unit selected by a higher-priority tier is reserved and cannot be selected by a lower tier. Within a tier, the solver applies these objectives in order:

1. **Maximum coverage:** find a matching with the greatest possible number of incident/unit pairs.
2. **Minimum aggregate ETA:** among maximum-cardinality matchings, minimize the sum of estimated response times. Each pair's ETA is rounded to the nearest microsecond for optimization.
3. **Older incidents first:** when the first two objectives tie, prefer the lexicographically oldest incident subset.
4. **Repeatability:** units are sorted by identifier and graph edges are inserted in a stable order so equal-cost paths are resolved deterministically.

The priority tiers are deliberately not combined into a single weighted problem. This makes the protection of higher-priority incidents explicit.

## Solver

The implementation constructs a directed residual network:

- A source connects to each incident with capacity one.
- Each eligible incident connects to each qualifying unit with capacity one.
- Each unit connects to the sink with capacity one.
- Reverse residual edges permit earlier assignments to be re-routed when a better global matching is found.

It repeatedly finds a least-cost augmenting path using Dijkstra's algorithm with reduced costs and vertex potentials. Augmentation continues until no source-to-sink path remains. At that point the flow is maximum. The edge costs encode the ETA objective and deterministic secondary preferences without allowing the secondary terms to outweigh a one-microsecond ETA difference.

The older-incident subset preference is encoded as a binary positional penalty. For a fixed number of assignments, selecting an earlier incident outweighs any combination of later incident positions. A bounded unit-index term follows that age term. Stable graph insertion order resolves remaining assignment permutations.

## Complexity and limits

Let V be the number of source, incident, unit and sink vertices; E the number of eligible incident/unit pairs plus source and sink edges; and F the number of assignments made in the tier.

With Dijkstra and non-negative reduced costs maintained by vertex potentials, the successive-shortest-augmenting-path approach has a practical bound of approximately O(F * E * log(V)) time and O(V + E) graph storage. Here F cannot exceed the smaller of the incident count and available unit count.

To bound input and graph growth, each priority tier is limited to:

- 500 incidents.
- 50,000 eligible incident/unit pairs.

The limits are checked before the flow solver runs. A scenario exceeding either bound fails with an explicit validation error.

## Guarantees and non-guarantees

For the supplied straight-line ETA inputs and within a priority tier, the flow solver finds a maximum-cardinality matching and a minimum aggregate ETA at microsecond precision. Its deterministic secondary costs define the older-incident subset preference.

This does not guarantee the fastest real-world arrival. Straight-line distance can differ materially from road distance, and average speed and preparation time are scenario inputs. The optimizer does not know about congestion, road closures, jurisdictional constraints, dispatch policy, vehicle-specific route restrictions, medical triage protocols, communications status, or field conditions.

EDEN produces planning suggestions only. A trained and authorized human remains responsible for any real response decision. Do not connect the prototype to live dispatch without independent safety, security, privacy, operational and field validation.
