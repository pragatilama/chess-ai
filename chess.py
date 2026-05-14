
import copy
import time

# ─── Constants ────────────────────────────────────────────────────────────────

EMPTY = '.'

# Piece values (centipawns)
VALUES = {'P': 100, 'N': 320, 'B': 330, 'R': 500, 'Q': 900, 'K': 20000}

# Piece-Square Tables — bonus for good positions (from White's perspective)
PST = {
    'P': [
        [ 0,  0,  0,  0,  0,  0,  0,  0],
        [50, 50, 50, 50, 50, 50, 50, 50],
        [10, 10, 20, 30, 30, 20, 10, 10],
        [ 5,  5, 10, 25, 25, 10,  5,  5],
        [ 0,  0,  0, 20, 20,  0,  0,  0],
        [ 5, -5,-10,  0,  0,-10, -5,  5],
        [ 5, 10, 10,-20,-20, 10, 10,  5],
        [ 0,  0,  0,  0,  0,  0,  0,  0],
    ],
    'N': [
        [-50,-40,-30,-30,-30,-30,-40,-50],
        [-40,-20,  0,  0,  0,  0,-20,-40],
        [-30,  0, 10, 15, 15, 10,  0,-30],
        [-30,  5, 15, 20, 20, 15,  5,-30],
        [-30,  0, 15, 20, 20, 15,  0,-30],
        [-30,  5, 10, 15, 15, 10,  5,-30],
        [-40,-20,  0,  5,  5,  0,-20,-40],
        [-50,-40,-30,-30,-30,-30,-40,-50],
    ],
    'B': [
        [-20,-10,-10,-10,-10,-10,-10,-20],
        [-10,  0,  0,  0,  0,  0,  0,-10],
        [-10,  0,  5, 10, 10,  5,  0,-10],
        [-10,  5,  5, 10, 10,  5,  5,-10],
        [-10,  0, 10, 10, 10, 10,  0,-10],
        [-10, 10, 10, 10, 10, 10, 10,-10],
        [-10,  5,  0,  0,  0,  0,  5,-10],
        [-20,-10,-10,-10,-10,-10,-10,-20],
    ],
    'R': [
        [ 0,  0,  0,  0,  0,  0,  0,  0],
        [ 5, 10, 10, 10, 10, 10, 10,  5],
        [-5,  0,  0,  0,  0,  0,  0, -5],
        [-5,  0,  0,  0,  0,  0,  0, -5],
        [-5,  0,  0,  0,  0,  0,  0, -5],
        [-5,  0,  0,  0,  0,  0,  0, -5],
        [-5,  0,  0,  0,  0,  0,  0, -5],
        [ 0,  0,  0,  5,  5,  0,  0,  0],
    ],
    'Q': [
        [-20,-10,-10, -5, -5,-10,-10,-20],
        [-10,  0,  0,  0,  0,  0,  0,-10],
        [-10,  0,  5,  5,  5,  5,  0,-10],
        [ -5,  0,  5,  5,  5,  5,  0, -5],
        [  0,  0,  5,  5,  5,  5,  0, -5],
        [-10,  5,  5,  5,  5,  5,  0,-10],
        [-10,  0,  5,  0,  0,  0,  0,-10],
        [-20,-10,-10, -5, -5,-10,-10,-20],
    ],
    'K': [
        [-30,-40,-40,-50,-50,-40,-40,-30],
        [-30,-40,-40,-50,-50,-40,-40,-30],
        [-30,-40,-40,-50,-50,-40,-40,-30],
        [-30,-40,-40,-50,-50,-40,-40,-30],
        [-20,-30,-30,-40,-40,-30,-30,-20],
        [-10,-20,-20,-20,-20,-20,-20,-10],
        [ 20, 20,  0,  0,  0,  0, 20, 20],
        [ 20, 30, 10,  0,  0, 10, 30, 20],
    ],
}

FILES = 'abcdefgh'

# Unicode chess symbols
SYMBOLS = {
    'wK': '♔', 'wQ': '♕', 'wR': '♖', 'wB': '♗', 'wN': '♘', 'wP': '♙',
    'bK': '♚', 'bQ': '♛', 'bR': '♜', 'bB': '♝', 'bN': '♞', 'bP': '♟',
}

# ─── Board Setup ──────────────────────────────────────────────────────────────

def init_board():
    """Returns a fresh 8x8 board with pieces in starting positions."""
    b = [[EMPTY]*8 for _ in range(8)]
    back = ['R','N','B','Q','K','B','N','R']
    for f, p in enumerate(back):
        b[0][f] = 'b' + p   # Black back rank
        b[1][f] = 'bP'      # Black pawns
        b[6][f] = 'wP'      # White pawns
        b[7][f] = 'w' + p   # White back rank
    return b

# ─── Helpers ──────────────────────────────────────────────────────────────────

def color(p): return p[0] if p != EMPTY else None
def ptype(p): return p[1] if p != EMPTY else None
def opp(c):   return 'b' if c == 'w' else 'w'
def in_bounds(r, f): return 0 <= r < 8 and 0 <= f < 8

def copy_board(b):
    return [row[:] for row in b]

# ─── Move Generation ──────────────────────────────────────────────────────────

def raw_moves(board, r, f):
    """Generate candidate moves for piece at (r,f), ignoring check."""
    p = board[r][f]
    if p == EMPTY: return []
    c, t = color(p), ptype(p)
    moves = []

    def slide(dr, df):
        nr, nf = r+dr, f+df
        while in_bounds(nr, nf):
            if color(board[nr][nf]) == c: break
            moves.append((nr, nf))
            if board[nr][nf] != EMPTY: break
            nr += dr; nf += df

    if t == 'P':
        d = -1 if c == 'w' else 1
        start_row = 6 if c == 'w' else 1
        # Forward
        if in_bounds(r+d, f) and board[r+d][f] == EMPTY:
            moves.append((r+d, f))
            if r == start_row and board[r+2*d][f] == EMPTY:
                moves.append((r+2*d, f))
        # Diagonal captures
        for df in (-1, 1):
            if in_bounds(r+d, f+df) and color(board[r+d][f+df]) == opp(c):
                moves.append((r+d, f+df))

    elif t == 'N':
        for dr, df in [(-2,-1),(-2,1),(-1,-2),(-1,2),(1,-2),(1,2),(2,-1),(2,1)]:
            nr, nf = r+dr, f+df
            if in_bounds(nr, nf) and color(board[nr][nf]) != c:
                moves.append((nr, nf))

    elif t == 'K':
        for dr in (-1,0,1):
            for df in (-1,0,1):
                if dr == 0 and df == 0: continue
                nr, nf = r+dr, f+df
                if in_bounds(nr, nf) and color(board[nr][nf]) != c:
                    moves.append((nr, nf))

    elif t == 'R':
        for dr, df in [(0,1),(0,-1),(1,0),(-1,0)]: slide(dr, df)

    elif t == 'B':
        for dr, df in [(1,1),(1,-1),(-1,1),(-1,-1)]: slide(dr, df)

    elif t == 'Q':
        for dr, df in [(0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)]:
            slide(dr, df)

    return moves

def is_in_check(board, c):
    """Returns True if color c's king is under attack."""
    # Find king
    kr, kf = -1, -1
    for r in range(8):
        for f in range(8):
            if board[r][f] == c + 'K':
                kr, kf = r, f
    if kr == -1: return True  # king captured (shouldn't happen normally)
    # Check if any opponent piece attacks the king
    for r in range(8):
        for f in range(8):
            if color(board[r][f]) == opp(c):
                if (kr, kf) in raw_moves(board, r, f):
                    return True
    return False

def legal_moves(board, r, f):
    """Returns legal moves for piece at (r,f) — filters out moves leaving king in check."""
    c = color(board[r][f])
    result = []
    for nr, nf in raw_moves(board, r, f):
        nb = copy_board(board)
        nb[nr][nf] = nb[r][f]
        nb[r][f] = EMPTY
        # Pawn promotion
        if ptype(nb[nr][nf]) == 'P' and (nr == 0 or nr == 7):
            nb[nr][nf] = c + 'Q'
        if not is_in_check(nb, c):
            result.append((nr, nf))
    return result

def all_legal_moves(board, c):
    """All legal moves for color c as list of (r, f, nr, nf)."""
    moves = []
    for r in range(8):
        for f in range(8):
            if color(board[r][f]) == c:
                for nr, nf in legal_moves(board, r, f):
                    moves.append((r, f, nr, nf))
    return moves

def apply_move(board, r, f, nr, nf):
    """Apply move and return new board."""
    nb = copy_board(board)
    nb[nr][nf] = nb[r][f]
    nb[r][f] = EMPTY
    # Pawn promotion to queen
    p = nb[nr][nf]
    if ptype(p) == 'P' and (nr == 0 or nr == 7):
        nb[nr][nf] = color(p) + 'Q'
    return nb

# ─── Evaluation ───────────────────────────────────────────────────────────────

def evaluate(board):
    """
    Static board evaluation from White's perspective.
    Positive = White is better. Negative = Black is better.

    Score = material count + positional bonuses (PST)
    """
    score = 0
    for r in range(8):
        for f in range(8):
            p = board[r][f]
            if p == EMPTY: continue
            c, t = color(p), ptype(p)
            val = VALUES[t]
            # PST bonus: white reads table top-down, black reads it bottom-up
            pst_r = r if c == 'w' else (7 - r)
            pst_bonus = PST.get(t, [[0]*8]*8)[pst_r][f]
            total = val + pst_bonus
            score += total if c == 'w' else -total
    return score

# ─── Minimax with Alpha-Beta Pruning ─────────────────────────────────────────

def minimax(board, depth, alpha, beta, maximizing):
    """
    Minimax algorithm with alpha-beta pruning.

    - depth: how many plies (half-moves) to look ahead
    - alpha: best score White can guarantee (starts at -infinity)
    - beta:  best score Black can guarantee (starts at +infinity)
    - maximizing: True when it's Black's turn (AI maximizes from Black's view)

    Alpha-beta pruning: if we find a branch where the opponent would never
    allow us to reach it (beta <= alpha), we stop searching that branch early.
    """
    c = 'b' if maximizing else 'w'
    moves = all_legal_moves(board, c)

    if depth == 0 or not moves:
        if not moves:
            if is_in_check(board, c):
                return -99999 if maximizing else 99999  # checkmate
            return 0  # stalemate
        return evaluate(board)

    if maximizing:
        best = float('-inf')
        for r, f, nr, nf in moves:
            nb = apply_move(board, r, f, nr, nf)
            score = minimax(nb, depth-1, alpha, beta, False)
            best = max(best, score)
            alpha = max(alpha, best)
            if beta <= alpha:
                break  # ← Alpha-beta cutoff (prune this branch)
        return best
    else:
        best = float('inf')
        for r, f, nr, nf in moves:
            nb = apply_move(board, r, f, nr, nf)
            score = minimax(nb, depth-1, alpha, beta, True)
            best = min(best, score)
            beta = min(beta, best)
            if beta <= alpha:
                break  # ← Alpha-beta cutoff (prune this branch)
        return best

def get_best_move(board, depth=3):
    """Find the best move for Black using minimax."""
    best_score = float('-inf')
    best_move = None
    for r, f, nr, nf in all_legal_moves(board, 'b'):
        nb = apply_move(board, r, f, nr, nf)
        score = minimax(nb, depth-1, float('-inf'), float('inf'), False)
        if score > best_score:
            best_score = score
            best_move = (r, f, nr, nf)
    return best_move

# ─── Display ─────────────────────────────────────────────────────────────────

def display_board(board, last_move=None):
    """Print the board with coordinates."""
    print()
    print('    a  b  c  d  e  f  g  h')
    print('  ┌' + '──┬'*7 + '──┐')
    for r in range(8):
        rank = 8 - r
        row_str = f'{rank} │'
        for f in range(8):
            p = board[r][f]
            sym = SYMBOLS.get(p, ' · ')
            # Highlight last move
            if last_move and ((r, f) == (last_move[0], last_move[1]) or
                              (r, f) == (last_move[2], last_move[3])):
                row_str += f'[{sym}]'  # brackets show last move
            else:
                row_str += f' {sym} '
            if f < 7:
                row_str += '│'
        row_str += f'│ {rank}'
        print(row_str)
        if r < 7:
            print('  ├' + '──┼'*7 + '──┤')
    print('  └' + '──┴'*7 + '──┘')
    print('    a  b  c  d  e  f  g  h')
    print()

def parse_move(s):
    """Parse 'e2e4' → (r, f, nr, nf). Returns None if invalid format."""
    s = s.strip().lower()
    if len(s) != 4: return None
    try:
        f  = FILES.index(s[0]); r  = 8 - int(s[1])
        nf = FILES.index(s[2]); nr = 8 - int(s[3])
    except (ValueError, IndexError):
        return None
    if not (in_bounds(r,f) and in_bounds(nr,nf)):
        return None
    return r, f, nr, nf

def to_alg(r, f, nr, nf):
    return FILES[f] + str(8-r) + FILES[nf] + str(8-nr)

# ─── Main Game Loop ───────────────────────────────────────────────────────────

def print_help():
    print("""
  Commands:
    e2e4     — move from e2 to e4 (source square + destination square)
    undo     — take back your last move (and the AI's reply)
    help     — show this message
    quit     — exit the game
""")

def main():
    print("=" * 50)
    print("       PYTHON CHESS — You are White (♙)")
    print("=" * 50)
    print_help()

    board = init_board()
    history = []   # list of (board_snapshot, last_move)
    move_number = 1
    last_move = None

    while True:
        display_board(board, last_move)

        # Check game state for White
        white_moves = all_legal_moves(board, 'w')
        if not white_moves:
            if is_in_check(board, 'w'):
                print("  ✗ Checkmate! Black wins.")
            else:
                print("  = Stalemate! It's a draw.")
            break

        if is_in_check(board, 'w'):
            print("  ⚠  You are in CHECK!")

        print(f"  Move {move_number} — White to play")

        # Get player input
        while True:
            try:
                cmd = input("  Your move: ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                print("\n  Goodbye!")
                return

            if cmd == 'quit':
                print("  Goodbye!")
                return
            if cmd == 'help':
                print_help()
                continue
            if cmd == 'undo':
                if len(history) < 2:
                    print("  Nothing to undo.")
                    continue
                history.pop()  # remove AI's last move
                history.pop()  # remove your last move
                if history:
                    board, last_move = history[-1]
                    board = copy_board(board)
                else:
                    board = init_board()
                    last_move = None
                move_number -= 1
                print("  Move undone.")
                display_board(board, last_move)
                white_moves = all_legal_moves(board, 'w')
                break

            parsed = parse_move(cmd)
            if parsed is None:
                print("  Invalid format. Use e.g. e2e4 (source + destination).")
                continue
            r, f, nr, nf = parsed
            if color(board[r][f]) != 'w':
                print("  No white piece there. Try again.")
                continue
            if (nr, nf) not in legal_moves(board, r, f):
                print("  Illegal move. Try again.")
                continue

            # Apply player move
            board = apply_move(board, r, f, nr, nf)
            last_move = (r, f, nr, nf)
            history.append((copy_board(board), last_move))
            print(f"  You played: {to_alg(r, f, nr, nf)}")
            break

        if cmd == 'quit': break

        display_board(board, last_move)

        # Check game state for Black
        black_moves = all_legal_moves(board, 'b')
        if not black_moves:
            if is_in_check(board, 'b'):
                print("  ✓ Checkmate! White wins!")
            else:
                print("  = Stalemate! It's a draw.")
            break

        # AI move
        print("  AI is thinking…")
        t0 = time.time()
        ai_move = get_best_move(board, depth=3)
        elapsed = time.time() - t0

        if ai_move:
            r, f, nr, nf = ai_move
            board = apply_move(board, r, f, nr, nf)
            last_move = ai_move
            history.append((copy_board(board), last_move))
            print(f"  AI played:  {to_alg(r, f, nr, nf)}  ({elapsed:.1f}s)")
        else:
            print("  AI has no moves.")
            break

        move_number += 1

    input("\n  Press Enter to exit.")

if __name__ == '__main__':
    main()