        ; Pulls the binary blobs into their segments: text font, and the two nets (written by export.py).
        .segment "FONT"
        .incbin "font.bin"
        .segment "W0IMG"
        .incbin "build/w0.bin"
        .segment "W1IMG"
        .incbin "build/w1.bin"
