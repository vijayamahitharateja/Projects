import numpy as np
import random

class LagrangianQLearning:
    def __init__(self, env):
        self.q = np.zeros((env.size, env.size, 4))
        self.lr = 0.1
        self.gamma = 0.99
        self.epsilon = 0.1

        self.lam = 1.0
        self.alpha = 0.01
        self.cost_limit = 0.05

    def act(self, state):
        if random.random() < self.epsilon:
            return random.randint(0, 3)
        return np.argmax(self.q[state])

    def update(self, s, a, r, cost, s_next):
        modified_reward = r - self.lam * cost

        self.q[s][a] += self.lr * (
            modified_reward + self.gamma * np.max(self.q[s_next]) - self.q[s][a]
        )

        self.lam = max(0, self.lam + self.alpha * (cost - self.cost_limit))
