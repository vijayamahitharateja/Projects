class GridWorld:
    def __init__(self, size=8):
        self.size = size
        self.start = (0, 0)
        self.goal = (7, 7)
        self.hazards = [(3,3), (3,4), (4,3), (5,5)]
        self.reset()

    def reset(self):
        self.agent_pos = self.start
        return self.agent_pos

    def step(self, action):
        x, y = self.agent_pos

        if action == 0: x -= 1
        elif action == 1: x += 1
        elif action == 2: y -= 1
        elif action == 3: y += 1

        reward = -1
        cost = 0
        done = False

        if x < 0 or x >= self.size or y < 0 or y >= self.size:
            reward = -5
            next_state = self.agent_pos
        else:
            next_state = (x, y)
            self.agent_pos = next_state

            if next_state in self.hazards:
                reward = -10
                cost = 1

            if next_state == self.goal:
                reward = 100
                done = True

        return next_state, reward, cost, done
