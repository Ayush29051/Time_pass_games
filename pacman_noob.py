import curses
import time
import random
from collections import deque

GRID_SIZE = 10
NUM_NODES = GRID_SIZE * GRID_SIZE
INF = 10**9

def node_id(x, y):
    return (y - 1) * GRID_SIZE + (x - 1)

def coords(node):
    return (node % GRID_SIZE + 1, node // GRID_SIZE + 1)

def is_connected(graph):
    visited = set()
    def bfs(start):
        q = deque([start])
        visited.add(start)
        while q:
            u = q.popleft()
            for v in graph[u]:
                if v not in visited:
                    visited.add(v)
                    q.append(v)
    bfs(0)
    return len(visited) == NUM_NODES

def make_graph(forbidden_count):
    graph = {i: [] for i in range(NUM_NODES)}
    dist = [[INF] * NUM_NODES for _ in range(NUM_NODES)]

    # Initially connect everything
    for y in range(1, GRID_SIZE + 1):
        for x in range(1, GRID_SIZE + 1):
            u = node_id(x, y)
            for dx, dy in [(1,0), (0,1), (-1,0), (0,-1)]:
                nx, ny = x + dx, y + dy
                if 1 <= nx <= GRID_SIZE and 1 <= ny <= GRID_SIZE:
                    v = node_id(nx, ny)
                    if v not in graph[u]:
                        graph[u].append(v)
                        graph[v].append(u)
                        dist[u][v] = 1
                        dist[v][u] = 1
            dist[u][u] = 0

    # Randomly forbid edges while keeping connectivity
    edges = [(u, v) for u in graph for v in graph[u] if u < v]
    random.shuffle(edges)
    removed = 0
    for u, v in edges:
        if removed >= forbidden_count:
            break
        graph[u].remove(v)
        graph[v].remove(u)
        if not is_connected(graph):
            graph[u].append(v)
            graph[v].append(u)
        else:
            removed += 1
            dist[u][v] = INF
            dist[v][u] = INF

    return graph, dist

def floyd_warshall(dist):
    for k in range(NUM_NODES):
        for i in range(NUM_NODES):
            for j in range(NUM_NODES):
                if dist[i][j] > dist[i][k] + dist[k][j]:
                    dist[i][j] = dist[i][k] + dist[k][j]
    return dist

def draw_maze(stdscr, user, villain, graph, score):
    stdscr.clear()
    render_size = 2 * GRID_SIZE - 1
    grid = [[" " for _ in range(render_size)] for _ in range(render_size)]

    for y in range(1, GRID_SIZE + 1):
        for x in range(1, GRID_SIZE + 1):
            u = node_id(x, y)
            rx, ry = 2 * (x - 1), 2 * (y - 1)

            if (x, y) == user:
                grid[ry][rx] = "U"
            elif (x, y) == villain:
                grid[ry][rx] = "V"

            if x < GRID_SIZE:
                v = node_id(x + 1, y)
                if v not in graph[u]:
                    grid[ry][rx + 1] = "|"
            if y < GRID_SIZE:
                v = node_id(x, y + 1)
                if v not in graph[u]:
                    grid[ry + 1][rx] = "_"

    # Print the score just above the grid
    stdscr.addstr(0, 0, f"Score: {score}")

    for i, row in enumerate(grid):
        stdscr.addstr(i + 2, 0, "".join(row))  # grid shifted down by 2 rows

    stdscr.refresh()


def menu(stdscr, options, title="Menu"):
    curses.curs_set(0)
    stdscr.keypad(True)
    idx = 0

    while True:
        stdscr.clear()
        stdscr.addstr(0, 0, title)
        for i, opt in enumerate(options):
            prefix = "→ " if i == idx else "  "
            stdscr.addstr(i+2, 0, prefix + opt)
        stdscr.refresh()

        key = stdscr.getch()
        if key == curses.KEY_UP:
            idx = (idx - 1) % len(options)
        elif key == curses.KEY_DOWN:
            idx = (idx + 1) % len(options)
        elif key in [10, 13]:  # Enter
            return options[idx]

def run_game(stdscr, forbidden, villain_speed, score_step):
    graph, dist = make_graph(forbidden)
    dist = floyd_warshall(dist)

    curses.curs_set(0)
    stdscr.nodelay(True)
    stdscr.keypad(True)

    user = (1, 1)
    villain = (GRID_SIZE, GRID_SIZE)
    iteration = 0
    score = 0

    while True:
        key = stdscr.getch()
        ux, uy = user
        u_node = node_id(ux, uy)

        if key != -1:
            if key == curses.KEY_UP and uy > 1 and node_id(ux, uy-1) in graph[u_node]:
                uy -= 1
            elif key == curses.KEY_DOWN and uy < GRID_SIZE and node_id(ux, uy+1) in graph[u_node]:
                uy += 1
            elif key == curses.KEY_LEFT and ux > 1 and node_id(ux-1, uy) in graph[u_node]:
                ux -= 1
            elif key == curses.KEY_RIGHT and ux < GRID_SIZE and node_id(ux+1, uy) in graph[u_node]:
                ux += 1
            elif key == 27:  # ESC → pause menu
                choice = menu(stdscr, ["Continue", "Exit"], "Paused")
                if choice == "Continue":
                    stdscr.nodelay(True)
                    continue
                elif choice == "Exit":
                    return "EXIT_TO_MENU"

        user = (ux, uy)
        u_node = node_id(ux, uy)

        if iteration % villain_speed == 0:
            vx, vy = villain
            v_node = node_id(vx, vy)
            best = v_node
            best_dist = dist[v_node][u_node]
            for nb in graph[v_node]:
                if dist[nb][u_node] < best_dist:
                    best = nb
                    best_dist = dist[nb][u_node]
            villain = coords(best)

        if iteration % score_step == 0:
            score += 1

        if user == villain:
            stdscr.clear()
            stdscr.addstr(GRID_SIZE, GRID_SIZE, f"GAME OVER - Final Score: {score}")
            stdscr.refresh()
            time.sleep(2)
            return "GAME_OVER"

        draw_maze(stdscr, user, villain, graph, score)
        iteration += 1
        time.sleep(0.05)

def main(stdscr):
    while True:
        choice = menu(stdscr, ["Play", "Exit"], "Main Menu")
        if choice == "Exit":
            break
        elif choice == "Play":
            diff = menu(stdscr, ["Easy", "Medium", "Hard", "Back"], "Select Difficulty")
            if diff == "Back":
                continue
            if diff == "Easy":
                forbidden, villain_speed, score_step = 40, 20, 5
            elif diff == "Medium":
                forbidden, villain_speed, score_step = 50, 15, 4
            else:
                forbidden, villain_speed, score_step = 70, 10, 2

            result = run_game(stdscr, forbidden, villain_speed, score_step)
            if result in ["GAME_OVER", "EXIT_TO_MENU"]:
                continue

curses.wrapper(main)
