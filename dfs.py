from board import Board


def dfs(board, visited, row):
    while row < board.n and board.cols[row] != Board.EMPTY:
        row += 1
    if row == board.n:
        yield ("solution",) if board.is_solution() else ("dead_end",)
        return
    for col in range(board.n):
        safe = col not in visited and not board.clashes(row, col)
        yield ("try", row, col, safe)
        if safe:
            visited.append(col)
            board.cols[row] = col
            yield ("place", row, col)
            yield from dfs(board, visited, row + 1)
            board.cols[row] = Board.EMPTY
            visited.pop()
            yield ("backtrack", row, col)
