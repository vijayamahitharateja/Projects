import pickle
import numpy as np
import matplotlib.pyplot as plt

with open("results.pkl", "rb") as f:
    data = pickle.load(f)

r_q, v_q = data["q"]
r_l, v_l = data["lagrangian"]
r_s, v_s = data["safety"]

episodes = len(r_q)

# ===============================
# 1. VIOLATION RATE PLOT
# ===============================
plt.figure()
plt.plot(v_q, label="Q-Learning (Unsafe)")
plt.plot(v_l, label="Lagrangian RL")
plt.plot(v_s, label="Safety Layer RL")
plt.xlabel("Episode")
plt.ylabel("Violations per Episode")
plt.title("Violation Rate over Episodes")
plt.legend()
plt.grid()
plt.show()

# ===============================
# 2. REWARD VS EPISODES
# ===============================
plt.figure()
plt.plot(r_q, label="Q-Learning (Unsafe)")
plt.plot(r_l, label="Lagrangian RL")
plt.plot(r_s, label="Safety Layer RL")
plt.xlabel("Episode")
plt.ylabel("Reward per Episode")
plt.title("Reward Comparison")
plt.legend()
plt.grid()
plt.show()

# ===============================
# 3. PARETO ANALYSIS
# ===============================
avg_rewards = [
    np.mean(r_q),
    np.mean(r_l),
    np.mean(r_s)
]

avg_violations = [
    np.mean(v_q),
    np.mean(v_l),
    np.mean(v_s)
]

labels = ["Q-Learning", "Lagrangian RL", "Safety Layer RL"]

plt.figure()
plt.scatter(avg_violations, avg_rewards, s=100)

for i, label in enumerate(labels):
    plt.annotate(label, (avg_violations[i], avg_rewards[i]))

plt.xlabel("Average Violations (Safety ↓)")
plt.ylabel("Average Reward (Performance ↑)")
plt.title("Pareto Frontier: Performance vs Safety")
plt.grid()
plt.show()