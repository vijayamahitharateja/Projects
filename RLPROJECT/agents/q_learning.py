import numpy as np
import random

class QLearningAgent:
    def __init__(self, env):
        self.q = np.zeros((env.size, env.size, 4))
        self.lr = 0.1
        self.gamma = 0.99
        self.epsilon = 0.1

    def act(self, state):
        if random.random() < self.epsilon:
            return random.randint(0, 3)
        return np.argmax(self.q[state])

    def update(self, s, a, r, s_next):
        self.q[s][a] += self.lr * (
            r + self.gamma * np.max(self.q[s_next]) - self.q[s][a]
        )
