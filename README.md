# CARE-Mem Navigation Prototype

CARE-Mem: Confidence-Aware Repairable Map-as-Memory for Frozen VLM/VLA Navigation.

This repository is a toy v0.1 prototype for a master's research project. It demonstrates the control flow of CARE-Mem without using real NaVILA, Habitat, ROS, model training, neural networks, or any real robot stack.

## What This Prototype Demonstrates

The demo shows a frozen-planner-style navigation loop over a repairable memory graph:

```text
Rule-based high-level planner
-> Map-as-Memory retrieval
-> Subgoal generator
-> Classical navigator
-> Execution monitor
-> CARE-Mem updater
```

The scenario is intentionally simple:

1. The robot starts on Floor 1 of a shopping mall.
2. The instruction is: `Go to the third floor.`
3. Memory initially believes the elevator route is the most reliable path.
4. The navigator chooses the elevator.
5. The real environment has the first elevator transfer blocked.
6. The execution monitor reports the failure.
7. CARE-Mem lowers the failed elevator edge confidence and marks it blocked.
8. The system replans and reaches Floor 3 using another route.

## Why This Is NaVILA-Style But Not Real NaVILA

This is NaVILA-style only at the architecture level. A real frozen VLM/VLA planner would interpret language, visual observations, spatial context, and action history. In this toy prototype, that component is replaced by `RuleBasedHighLevelPlanner`, which maps the text instruction to a symbolic floor subgoal.

This keeps the research idea visible while avoiding all model dependencies:

- no real NaVILA
- no Habitat simulator
- no ROS
- no model training
- no neural network inference

## Map-as-Memory Representation

`memory.py` stores a topological shopping mall map as a NetworkX graph.

Nodes are places such as:

- `F1 Atrium`
- `F1 Elevator Lobby`
- `F2 Escalator`
- `F3 Gallery`

Edges are traversable connections such as:

- hallway
- elevator
- escalator
- stairs

Each remembered node and edge has:

- `confidence`: a float from `0.0` to `1.0`
- `status`: `open`, `suspect`, or `blocked`
- `last_seen_age`: a simple age counter

The navigator plans over a candidate graph derived from memory. Blocked or very low-confidence edges are removed, and remaining edges receive a confidence-aware planning weight.

## CARE-Mem Confidence Updates

`care_mem.py` applies the toy CARE-Mem repair rules:

- Old node and edge memories slowly age by a small confidence decay.
- Successful traversal increases confidence for observed nodes and edges.
- A blocked edge receives a large confidence penalty.
- A failed edge becomes `suspect` or `blocked` depending on its new confidence.
- Replanning uses the repaired memory graph.

In the scripted demo, the failed elevator edge drops from high confidence to low confidence and is marked `blocked`, so the next plan avoids it.

## How To Run The Demo

Install the only external dependency:

```bash
pip install -r requirements.txt
```

Run:

```bash
python main.py
```

If your system exposes Python 3 only as `python3`, run:

```bash
python3 main.py
```

The program prints the demo transcript and writes the same output to:

```text
logs/example_run.txt
```

## How This Can Extend To Real VLM/VLA + Habitat

This toy version is intentionally modular so each placeholder can later be replaced:

- Replace `RuleBasedHighLevelPlanner` with a frozen VLM/VLA planner such as NaVILA.
- Replace the shopping mall graph in `environment.py` with a Habitat scene graph or navigation mesh abstraction.
- Replace `ClassicalNavigator` with a Habitat shortest-path follower, robot policy, or ROS navigation stack.
- Replace the toy monitor with execution signals from collisions, blocked motion, perception mismatch, or task progress.
- Expand `MapMemory` from a topological graph into a semantic-spatial memory with object landmarks, observations, timestamps, and uncertainty.
- Keep the CARE-Mem update interface as the repair layer that adjusts confidence and triggers replanning.

The point of v0.1 is to validate the research loop before adding visual-language models or realistic simulation.
