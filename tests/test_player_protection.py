"""Compile the actual stat-write override against a tiny synthetic guest."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


OVERRIDES = Path(__file__).resolve().parents[1] / 'overrides/eboot.json'


class PlayerProtection(unittest.TestCase):
    def test_stat_write(self):
        manifest = json.loads(OVERRIDES.read_text(encoding='utf-8'))
        self.assertIn('player_protection', manifest['features'])
        entry, = [e for e in manifest['overrides'] if e['address'] == '8137531e']
        self.assertEqual(entry['insn'], 'str r2, [r3]')
        compiler = shutil.which('c++') or shutil.which('clang++')
        zig = shutil.which('zig')
        if not compiler and not zig:
            self.skipTest('requires c++ or zig')
        command = [compiler] if compiler else [zig, 'c++']
        source = """
#include <stdint.h>
struct Context { uint32_t reserved; uint32_t r[4]; };
constexpr uint32_t actor = 0x85000000, hp = actor + 0x1b4;
uint32_t tag, result;
uint32_t rd32(uint32_t addr) { return addr == actor ? tag : 50; }
void wr32(uint32_t, uint32_t value) { result = value; }
void apply(Context *ctx) {
""" + '\n'.join(entry['code']) + """
}
int main() {
    // host flags, receiver, destination, input, expected output
    const uint32_t cases[][5] = {
        {actor | 2, actor, hp, 0, 50},
        {actor | 3, actor, hp, 42, 50},
        {actor | 2, actor, hp, UINT32_MAX, 50},
        {actor | 2, actor, hp, 60, 60},
        {actor | 2, actor, hp + 8, 20, 20},
        {actor | 2, actor + 4, hp, 5, 5},
        {0, actor, hp, 5, 5},
        {1, actor, hp, 5, 5},
    };
    tag = 0x8241768c;
    for (auto &row : cases) {
        result = 50;
        Context ctx{row[0], {row[1], 0, row[3], row[2]}};
        apply(&ctx);
        if (result != row[4]) return 1;
    }
    tag = 0;
    Context other{actor | 2, {actor, 0, 10, hp}};
    apply(&other);
    return result == 10 ? 0 : 2;
}
"""
        with tempfile.TemporaryDirectory() as work:
            cpp = Path(work) / 'guard.cpp'
            exe = Path(work) / 'guard.exe'
            cpp.write_text(source, encoding='utf-8')
            subprocess.run([*command, '-std=c++17', str(cpp), '-o', str(exe)], check=True, cwd=work)
            subprocess.run([str(exe)], check=True, timeout=5)
