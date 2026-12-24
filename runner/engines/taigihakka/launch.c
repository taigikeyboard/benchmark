// launch <library> <program>: runs the program with the library in it. sandbox-exec drops DYLD_ variables, so they are set after it.
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

int main(int count, char **arguments) {
    if (count != 3) return 2;
    setenv("DYLD_INSERT_LIBRARIES", arguments[1], 1);
    execv(arguments[2], arguments + 2);
    perror(arguments[2]);
    return 1;
}
