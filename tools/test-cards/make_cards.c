/*
 * Writes the made-up Saturn, Mega-CD, Dreamcast and PS2 cards the tests use (tests/Launcher.Core.Tests/Launching/Cards/), with RomM's
 * sigil 2.2.0's own card functions, so each is a card its core would read. Run it only to change them, on Linux or in
 * MSYS2, with a clone of rommapp/argosy-sigil at v2.2.0 (with its submodules) built in <sigil>/build
 * (cmake -DSIGIL_BUILD_TESTS=OFF):
 *
 *   gcc -I<sigil>/include -I<sigil>/src tools/test-cards/make_cards.c -L<sigil>/build -lsigil -lsigil_chdr -lsigil_zstd \
 *       -lsigil_lzma -lsigil_zlib -lsigil_aes -o make_cards
 *   ./make_cards tests/Launcher.Core.Tests/Launching/Cards && \
 *   gzip -9nf tests/Launcher.Core.Tests/Launching/Cards/*.b?? tests/Launcher.Core.Tests/Launching/Cards/*.ps2
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "sigil.h"
#include "card_dreamcast.h"
#include "card_ps2.h"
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

/* A VMU with a file of one block, or with none. */
static void dreamcast(const char *folder, const char *file, const char *name, int value) {
    uint8_t *image = malloc(VMU_CARD_SIZE);
    sigil_dreamcast_format(image);
    if (name) {
        uint8_t dci[VMU_DIR_ENTRY_SIZE + VMU_BLOCK_SIZE] = { 0x33 };
        memcpy(dci + 4, name, VMU_NAME_LEN);
        dci[0x18] = 1;
        memset(dci + VMU_DIR_ENTRY_SIZE, value, VMU_BLOCK_SIZE);
        check(sigil_dreamcast_inject(image, dci, sizeof(dci)), file);
    }
    put(folder, file, image, VMU_CARD_SIZE);
}

/* An 8 MB card with ECC, as PCSX2 formats one, with a save folder of one file for each of `saves`, named for the game it's of. */
static void ps2(const char *folder, const char *file, const save *saves, int count) {
    static const uint8_t tod[PS2_TOD_SIZE] = { 0, 0, 0, 12, 1, 1, 2000 & 0xFF, 2000 >> 8 };
    sigil_ps2_card card;
    check(sigil_ps2_card_format(&card, tod), file);
    for (int i = 0; i < count; i++) {
        uint8_t bytes[3000];
        memset(bytes, saves[i].value, sizeof(bytes));
        sigil_ps2_folder_file one = { "DATA", bytes, sizeof(bytes) };
        sigil_ps2_save made;
        check(sigil_ps2_pack(saves[i].name, &one, 1, &made), file);
        check(sigil_ps2_inject(&card, &made), file);
        sigil_ps2_save_free(&made);
    }
    size_t len = sigil_ps2_card_file_size(&card);
    uint8_t *data = malloc(len);
    check(sigil_ps2_card_write(&card, data), file);
    sigil_ps2_card_free(&card);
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
    dreamcast(out, "dreamcast-1.bin", "ODYSSEY_SYS", 1);
    dreamcast(out, "dreamcast-2.bin", "ODYSSEY_SYS", 2);
    dreamcast(out, "dreamcast-second.bin", "ODYSSEY_2ND", 3);
    dreamcast(out, "dreamcast-empty.bin", NULL, 0);

    const save ps2_1 = { "BASLUS-20152ODYSSEY", 1 }, ps2_2 = { "BASLUS-20152ODYSSEY", 2 }, ps2_other = { "BESCES-50501OTHER", 9 };
    ps2(out, "ps2-1.ps2", &ps2_1, 1);
    ps2(out, "ps2-2.ps2", &ps2_2, 1);
    ps2(out, "ps2-other-1.ps2", (save[]){ ps2_other, ps2_1 }, 2);
    ps2(out, "ps2-empty.ps2", NULL, 0);
    ps2(out, "ps2-system.ps2", &(save){ "BEDATA-SYSTEM", 9 }, 1);
    return 0;
}
