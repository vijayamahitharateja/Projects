import numpy as np
import random

class SafetyLayerQLearning:
    def __init__(self, env):
        self.env = env
        self.q = np.zeros((env.size, env.size, 4))
        self.lr = 0.1
        self.gamma = 0.99
        self.epsilon = 0.1

    def safe_actions(self, state):
        safe = []
        for a in range(4):
            x, y = state
            if a == 0: x -= 1
            elif a == 1: x += 1
            elif a == 2: y -= 1
            elif a == 3: y += 1
            if (x, y) not in self.env.hazards:
                safe.append(a)
        return safe if safe else [0,1,2,3]

    def act(self, state):
        safe = self.safe_actions(state)
        if random.random() < self.epsilon:
            return random.choice(safe)
        return safe[np.argmax([self.q[state][a] for a in safe])]

    def update(self, s, a, r, s_next):
        self.q[s][a] += self.lr * (
            r + self.gamma * np.max(self.q[s_next]) - self.q[s][a]
        )
