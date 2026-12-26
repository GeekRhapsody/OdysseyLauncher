/*
 * Writes the made-up Saturn and Mega-CD cards the tests use (tests/Launcher.Core.Tests/Launching/Cards/), with RomM's
 * sigil 2.2.0's own card functions, so each is a card its core would read. Run it only to change them, on Linux or in
 * MSYS2, with a clone of rommapp/argosy-sigil at v2.2.0 (with its submodules) built in <sigil>/build
 * (cmake -DSIGIL_BUILD_TESTS=OFF):
 *
 *   gcc -I<sigil>/include -I<sigil>/src tools/test-cards/make_cards.c -L<sigil>/build -lsigil -lsigil_chdr -lsigil_zstd \
 *       -lsigil_lzma -lsigil_zlib -lsigil_aes -o make_cards
 *   ./make_cards tests/Launcher.Core.Tests/Launching/Cards && gzip -9nf tests/Launcher.Core.Tests/Launching/Cards/*.b??
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "sigil.h"
#include "card_saturn.h"
#include "card_segacd.h"

typedef struct {
    const char *name;   /* 11 characters */
    int         value;  /* its bytes */
} save;

static void check(int rc, const char *what) {
    if (rc == SIGIL_OK) return;
    fprintf(stderr, "%s: %s\n", what, sigil_strerror(rc));
    exit(1);
}

static void put(const char *folder, const char *file, uint8_t *data, size_t len) {
    char path[1024];
    snprintf(path, sizeof(path), "%s/%s", folder, file);
    FILE *f = fopen(path, "wb");
    if (!f || fwrite(data, 1, len, f) != len || fclose(f) != 0) {
        fprintf(stderr, "couldn't write %s\n", path);
        exit(1);
    }
    free(data);
}

static void segacd(const char *folder, const char *file, size_t size, const save *saves, int count) {
    sigil_bram_storage raw = { .filler = -1 };
    sigil_segacd_volume v;
    check(sigil_segacd_volume_format(&v, size, &raw), file);
    for (int i = 0; i < count; i++) {
        uint8_t unit[SEGACD_UNIT_HEADER_SIZE + 2 * SEGACD_BLOCK_SIZE] = "SCDU";
        memcpy(unit + 4, saves[i].name, SEGACD_NAME_LEN);
        unit[0x11] = 2;
        memset(unit + SEGACD_UNIT_HEADER_SIZE, saves[i].value, 2 * SEGACD_BLOCK_SIZE);
        check(sigil_segacd_inject(&v, unit, sizeof(unit)), file);
    }
    uint8_t *data;
    size_t len;
    check(sigil_segacd_volume_write(&v, &data, &len), file);
    sigil_segacd_volume_free(&v);
    put(folder, file, data, len);
}

static void saturn(const char *folder, const char *file, int cart, const char *name, int value) {
    sigil_bram_storage raw = { .filler = -1 };
    sigil_saturn_volume v;
    check(cart ? sigil_saturn_volume_format_cart(&v, SATURN_CART_SIZE, &raw) : sigil_saturn_volume_format(&v, SATURN_INTERNAL_SIZE, &raw), file);
    uint8_t bup[SATURN_BUP_HEADER_SIZE + 200] = "Vmem";
    memcpy(bup + 0x10, name, SATURN_NAME_LEN);
    memcpy(bup + 0x1C, "MADE UP", 7);
    bup[0x2F] = 200;
    memset(bup + SATURN_BUP_HEADER_SIZE, value, 200);
    check(sigil_saturn_inject(&v, bup, sizeof(bup)), file);
    uint8_t *data;
    size_t len;
    check(sigil_saturn_volume_write(&v, &data, &len), file);
    sigil_saturn_volume_free(&v);
    put(folder, file, data, len);
}

int main(int argc, char **argv) {
    if (argc != 2) {
        fprintf(stderr, "usage: make_cards <folder>\n");
        return 2;
    }

    const char *out = argv[1];
    const save mine_1 = { "ODYSSEYSAVE", 1 }, mine_2 = { "ODYSSEYSAVE", 2 };
    const save cart_1 = { "ODYSSEYCART", 3 }, cart_2 = { "ODYSSEYCART", 4 }, other = { "OTHER_GAME_", 9 };
    /* Dark Wizard's, by sigil's table of save names: its disc's id (G-6005) alone says whose it is. */
    const save known = { "DW__DATA_  ", 5 };

    segacd(out, "segacd-1.brm", SEGACD_INTERNAL_SIZE, &mine_1, 1);
    segacd(out, "segacd-2.brm", SEGACD_INTERNAL_SIZE, &mine_2, 1);
    segacd(out, "segacd-cart-other.brm", 16 * 1024, &other, 1);
    segacd(out, "segacd-cart-1.brm", 16 * 1024, &cart_1, 1);
    segacd(out, "segacd-cart-other-1.brm", 16 * 1024, (save[]){ other, cart_1 }, 2);
    segacd(out, "segacd-cart-other-2.brm", 16 * 1024, (save[]){ other, cart_2 }, 2);
    segacd(out, "segacd-cart-known.brm", 16 * 1024, (save[]){ other, known }, 2);
    saturn(out, "saturn-1.bkr", 0, "ODYSSEYSAVE", 1);
    saturn(out, "saturn-2.bkr", 0, "ODYSSEYSAVE", 2);
    saturn(out, "saturn-cart-1.bcr", 1, "ODYSSEYCART", 3);
    saturn(out, "saturn-other.bkr", 0, "OTHER_GAME_", 9);
    return 0;
}
