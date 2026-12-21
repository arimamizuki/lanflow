# Assemble to a flat data fixture. Never link or execute this object.
.text
.code32
movl $0, %eax
.Lagain:
addl $256, %eax
cmpl $768, %eax
jne .Lagain
inb $16, %al
outb %al, $17
hlt
