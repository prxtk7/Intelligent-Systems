# Assignment text (extracted from Assignment.pdf)

> Plain-text extraction of the official assignment sheet for quick reference.
> The PDF is the authoritative version; formatting may be lost here.

Intelligent Systems
Assignment Sheet
Group size: 3 – 4 people
Deadline for group formation: 19.10.26
Exam registration deadline: 02.11.26
Interim presentation: 07.12.2026
Submission deadline: 28.02.2027
For any questions regarding the assignement, please contact Cem Yesil.
Contents
0 General Notes 2
1 Introduction to Scheduling and Simple Heuristics 5
2 Constraint Satisfaction Scheduling 7
3 Improvement Heuristics 8
4 Single Solution-Based Metaheuristics 9
5 Population-Based Metaheuristics 10
6 Optional: Advanced Topics (Student’s Choice) 12
1

0 General Notes
The exam type in the module Intelligent Systems is a portfolio, consisting of a single
assignment structured into six parts and a single interim presentation. The complete
portfolio (aside from the optional part 6) must be completed and passed in order to pass
the module. You must form a group and join it via the Group feature in Stud.IP (Tab
”Participants”  ”Groups”).
Your work and results for all parts of the portfolio must be formally documented,
and the resulting document must be uploaded to your group’s folder in STUD.IP. The
assignment is described in detail below and can be completed at any time, as long as the
results and full documentation are uploaded prior to the stated deadline. Please note,
that the sixth part of the assignment is optional. The assignment follows the lectures
structures and should be completed in the given order during the semester. Grading will
be based on the documentation you submit, but you must also submit cleanly written
and commented source code for all software components you develop. The assignment is
formulated openly to allow room for creativity.
For questions regarding the assignment, please contact Cem Yesil. Issues will be ad-
dressed in the most suitable way (e.g. e-mail, online meeting, or STUD.IP forum). Ques-
tions of general interest will be cross-posted to the STUD.IP forum or wiki, including
answers or hints.
On the 07.12.2026, each group will have an 10 min interim presentation. Please pre-
pare slides detailing your progress, first results, and plans regarding the assignment. I
recommend having at least Part 3 finished until then. You may use the presentation as
an opportunity to get feedback on your work.
Implementation Notes
 Projects must be written in Python or Java and include a Conda environment
file (environment.yml) or a Maven/Gradle build file (pom.xml / build . gradle) to
manage dependencies and reproducibility.
 Try to write clean, readable, self-explanatory code and add meaningful code com-
ments.
 Any GUI or other visualization component of the software is not required (statistics,
graphs, etc. in the documentation however should be represented by appropriate
figures).
 Do not over-engineer the software: Grading is based on what you did, why you did
things the way you did them, the scientific process, the analytical results, and the
interpretation of those results and not how you did it (the software).
2

 You may use standard libraries (e.g. Gson, numpy, matplotlib), but no dedicated
heuristic or metaheuristic packages. All algorithms must be implemented from first
principles.
 When you using python, use Numpy’s vectorized operations, when sensible
Documentation Notes
 The documentation must be written in German or English.
 The documentation is limited to 30 to 35 pages (excluding the appendix).
 Due to the given length limitations, do not explain the basics at a general level, but
concentrate on your individual application of the basics you have learned through
the lecture and exercise.
 Don’t forget to include the names of the group members and the number of your
group on the title pages of your documentations.
 Place most value on justifications for important decisions made by you (the ”why”)!
 To guide you though writing the documentation, each task comes with a couple
of Possible Research Questions. If you identify interesting questions or extensions
within the scope of the assignment, you are encouraged to investigate and evaluate
them.
 All group participants are graded equally. (Optional: If you want indivual grades,
indicate who worked on which part.)
Your documentation should include the following aspects.
1. Design
a) Describe and explain your design choices for data structures, models, assump-
tions, and limitations.
2. Implementation
a) Show and explain your system architecture design adhering to the given re-
quirements.
3. Benchmarking Results
a) Explain your evaluation setup with the chosen problems, parameters, and ex-
perimental conditions.
3

b) Record your benchmarks of the various algorithms on different problems. Choose
a small, medium, and large problem instance as basis to benchmark all algo-
rithms.
c) For non-deterministic algorithms include 10 runs and record min, max, mean,
and average, variance.
4. Evaluation & Discussion
a) Compare the performance and convergence of the algorithms
b) Interpret these results and describe the gained insights.
c) Discuss the strength and weaknesses of your used approaches.
4

1 Introduction to Scheduling and Simple Heuristics
In this exercise series, you will gradually develop a system capable of solving and op-
timizing Job Shop Scheduling Problems (JSSP) using a variety of exact, heuristic, and
metaheuristic optimization techniques.
The JSSP is a combinatorial optimization problem, where a given number of jobs are
must be assigned to a given number of resources (machines). Each job consists of at least
one operation, which must be executed on a specific machine. After all operations have
been completed, the job is completed.
The overall goal is to optimize the solution quality while respecting all hard constraints:
1. All jobs must be scheduled.
2. No machine may process more than one operation at a time.
3. The order of operations within a job must be maintained.
Examples for the objective functions to evaluate solution quality are makespan, tardi-
ness, and idle time.
You will benchmark different algorithmic strategies using provided JSON-formatted
datasets (e.g. ft06 6 jobs 6 resources . json). Each file contains a resources array (listing
all machines) and a jobs array, where each job includes a list of operations with their
respective order index, duration, and required resource.
5

1.1 Tasks
1. Data Import and Representation
 Load and parse provided JSON benchmark files.
 Extract and model the following elements:
– Resources (Machines): Unique IDs and their availability.
– Jobs: A sequence of ordered operations.
– Operations: Processing time and assigned resource.
2. System Architecture Design: Design a modular system architecture that allows
a) Plug-and-play use of different algorithms.
b) Loading and solving different problem instances from JSON.
c) Central coordination of solution evaluation (e.g. solution quality calculation).
d) Visualization of schedules
3. Implement simple constructive heuristics
 First In, First Out (FIFO)
 Shortest Processing Time (SPT)
1.2 Research Question
 How do different simple constructive heuristics (FIFO, EDD, SPT) influence solution
quality and machine utilization across varying problem sizes and structures?
 How does the computational complexity and runtime of these heuristics scale with
the number of jobs and machines?
 What software design principles and design patterns best support extensibility for
future algorithmic integration (e.g. metaheuristics, agent-based scheduling)?
 What patterns or trends emerge when comparing heuristic performance across small,
medium, and large benchmark instances?
 Do different heuristics tend to produce structurally distinct schedules (e.g. machine
bottlenecks, idle time patterns), and how can these patterns guide future optimiza-
tion strategies?
6

2 Constraint Satisfaction Scheduling
2.1 Tasks
1. CSP Formulation
 Model each operation as a variable with domain = possible start times.
 Define constraints:
– Precedence constraints between operations of the same job.
– Resource constraints ensuring no overlapping operations on the same ma-
chine.
 Define the objective function
2. Solver Implementation
 Implement or integrate a CSP solver (e.g. backtracking, forward checking, or
constraint propagation).
 Allow configurable search strategies (e.g. variable/value ordering heuristics).
3. Integration and Benchmarking
 Reuse the same JSON-based problem format.
 Ensure the CSP solution integrates with the existing schedule visualization and
objective function evaluation modules.
2.2 Possible Research Questions
 How does the formulation of the JSSP as a Constraint Satisfaction Problem (CSP)
differ from the heuristic formulations?
 How does the solution quality and computational effort of the CSP-based solver
compare to heuristic approaches from previous parts?
 How does problem size influence the feasibility and runtime of CSP-based scheduling
methods?
7

3 Improvement Heuristics
3.1 Tasks
Combine constructive Heuristics with improvement heuristics.
1. Neighborhood Definition
 Define neighborhood structures (e.g. swap adjacent operations, reorder job
sequences, insert-move).
2. Local Search Algorithms
 Implement hill climbing or iterative improvement strategies.
 Allow configuration of stopping criteria (e.g. no improvement threshold, max
iterations).
3. Hybridization
 Use a previously developed constructive heuristic (e.g. EDD) as the starting
point.
 Visualize convergence behavior (solution quality vs. iterations).
3.2 Possible Research Questions
 How do different neighborhood structures (e.g. swap, insertion, reordering) influence
the exploration capability of local search and the quality of the final schedules?
 How do stopping criteria and acceptance policies (e.g. strict improvement vs. non-
improving moves) affect convergence speed and susceptibility to local optima?
 How does the choice of initial solution (e.g. starting from EDD vs. SPT sched-
ule) impact the final solution quality and convergence trajectory of local search
algorithms?
 What are the typical convergence patterns (e.g. rapid early improvements vs. slow
refinement), and how do they vary across problem sizes and neighborhood defini-
tions?
8

4 Single Solution-Based Metaheuristics
4.1 Tasks
 Implement a single solution-based metaheuristic (eg. Simulated Annealing,
Great Deluge, Tabu Search)
– Neighborhood generation
– Acceptance criterion
– Cooling / control schedule
 Parameterization and Benchmarking
– Implement flexible configuration for hyperparameters (e.g. temperature decay,
tabu list size).
– Support multiple runs to assess stochastic performance.
 Visualization and Analysis
– Record iteration-wise objective function evolution.
– Integrate performance logging for statistical analysis.
4.2 Possible Research Questions
 How do key hyperparameters (e.g. temperature schedule, cooling rate, tabu list
size) influence convergence behavior, solution quality, and computational cost?
 How effectively do different acceptance criteria and control schedules balance explo-
ration of new solutions against exploitation of locally optimal ones?
 How consistent are the results of stochastic metaheuristics across multiple indepen-
dent runs, and what does this reveal about algorithm stability and robustness?
 How do metaheuristics compare to basic local search in terms of solution quality,
convergence rate, and computational effort across small, medium, and large problem
instances?
9

5 Population-Based Metaheuristics
5.1 Tasks
 Implement a genetic algorithm (GA) for JSSP
 Ensure a modular design for components such as
– Representation / Encoding: Define how a schedule is represented (e.g. opera-
tion sequence, machine-based encoding).
– Initialization: Generate a diverse initial population (e.g. random or heuristic-
based seeding).
– Fitness Evaluation
 Operator Design
– Implement and compare different crossover and mutation operators suitable
for scheduling
– Allow configuration of crossover and mutation probabilities.
– Incorporate optional elitism or replacement strategies to maintain high-quality
solutions.
 Performance Evaluation and Visualization
– Plot convergence curves (best fitness vs. generations).
– Measure population diversity (e.g. fitness variance, distinct individuals).
– Compare results to best-performing single-solution metaheuristic.
5.2 Possible Research Questions
 How do different genetic operators (crossover and mutation types) affect the GA’s
ability to generate feasible and high-quality schedules?
 How does population size influence exploration capability, convergence speed, and
final solution quality?
 What is the impact of crossover and mutation probabilities on the balance between
exploration and exploitation?
 How do different parent selection strategies (e.g. tournament vs. roulette-wheel)
affect convergence behavior and population diversity?
10

 What mechanisms (e.g. mutation strength, elitism, replacement strategies) best
maintain genetic diversity and prevent premature convergence?
 How does the GA’s performance (in terms of fitness, convergence rate, and robust-
ness across runs) compare to single-solution metaheuristics like Simulated Annealing
or Tabu Search?
 How does the GA scale with problem size (small, medium, large JSSP instances),
and what are the observed computational trade-offs?
 How do the number of fitness function evaluation relate to solution quality and
problem size?
11

6 Optional: Advanced Topics (Student’s Choice)
Further your understanding of optimization problems and algorithms, implementing and
testing
Choose one of the following extensions:
 Swarm Intelligence - Use Swarm Intelligence for solving the JSP
 Robust Optimization - Handle uncertainty in job durations or machine availability.
 Online / Reactive Scheduling - Adapt to dynamically arriving jobs or changing
system states.
 Multi-Objective Optimization - Optimize trade-offs (e.g. makespan vs. tardiness).
 Hybrid Metaheuristics - Combine algorithms (e.g. Memetic Algorithm, RL-EA).
 Enhanced Evolutionary Techniques - Employ enhanced strategies to promote explo-
ration/ exploitation-balance and maintain diversity (eg. adaptive control, niching)
 Multisite Scheduling - Extend the model to multiple factories or distributed systems.
 Decentralised Scheduling - Use agent-based scheduling for solving more complex
JSP
6.1 Documentation Focus
 Clearly define your chosen extension and its motivation.
 Explain your model, approach, and findings.
 Visual and quantitative comparison to baseline methods.
 Discussion of scalability, robustness, and future extensions.
12
