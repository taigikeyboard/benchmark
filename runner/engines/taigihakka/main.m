// Types sentences into Taigi-Hakka IME: the same program, seen from outside, as ../taigikeyboard/src/main.rs.
// Its engine is inside the app's own executable, so this library is loaded into a copy of the app (launch.c) and takes
// over where the app would start waiting for events. Its files and settings follow HOME, which runner/engine.py points
// at an empty folder. The library never registers an input source or starts an input method server.
#import <Cocoa/Cocoa.h>
#import <InputMethodKit/InputMethodKit.h>
#import <objc/message.h>
#import <objc/runtime.h>

enum { CONFIRM_LIMIT = 60 };

/// The text field.
@interface Field : NSObject
@property(strong) NSMutableString *text;
@property(copy) NSString *preedit;
@end

/// Stands in for the input method server, which the app refuses to start without.
@interface NoServer : NSObject
@end

@implementation NoServer
- (instancetype)initWithName:(NSString *)name bundleIdentifier:(NSString *)identifier { return [super init]; }
@end

static NSString *plain(id text) { return [text isKindOfClass:NSAttributedString.class] ? [text string] : text; }

@implementation Field
- (void)insertText:(id)text replacementRange:(NSRange)range {
    [self.text appendString:plain(text)];
    self.preedit = @"";
}
- (void)setMarkedText:(id)text selectionRange:(NSRange)selection replacementRange:(NSRange)range { self.preedit = plain(text); }
- (NSDictionary *)attributesForCharacterIndex:(NSUInteger)index lineHeightRectangle:(NSRect *)rectangle {
    if (rectangle) *rectangle = NSMakeRect(100, 100, 1, 20);
    return @{};
}
- (NSString *)bundleIdentifier { return @"benchmark"; }
- (void)overrideKeyboardWithKeyboardNamed:(NSString *)name {}
@end

static void press(IMKInputController *controller, Field *field, unichar key) {
    NSString *text = [NSString stringWithCharacters:&key length:1];
    NSEvent *event = [NSEvent keyEventWithType:NSEventTypeKeyDown location:NSZeroPoint modifierFlags:0 timestamp:0 windowNumber:0
                                       context:nil characters:text charactersIgnoringModifiers:text isARepeat:NO keyCode:key == ' ' ? 49 : 0];
    if (![controller handleEvent:event client:field]) [field.text appendString:text];
}

/// What its candidate window would list after the keys and the confirm key.
static NSArray *candidates(IMKInputController *controller, Field *field, const char *keys, ssize_t length) {
    for (ssize_t i = 0; i < length; i++) press(controller, field, keys[i]);
    if (!field.preedit.length) return @[];
    press(controller, field, ' ');
    if (!field.preedit.length) return @[ field.text ];  // the only one goes straight into the text
    NSMutableArray *found = [NSMutableArray new];
    NSUInteger count = ((NSUInteger (*)(id, SEL, id))objc_msgSend)(controller, NSSelectorFromString(@"candidateCountForController:"), nil);
    for (NSUInteger i = 0; i < count; i++)
        [found addObject:plain(((id (*)(id, SEL, id, NSUInteger))objc_msgSend)(controller, NSSelectorFromString(@"candidateController:candidateAtIndex:"), nil, i))];
    for (int i = 0; field.preedit.length && i < CONFIRM_LIMIT; i++) press(controller, field, 27);
    return found;
}

static void say(NSDictionary *value) {
    NSMutableData *line = [[NSJSONSerialization dataWithJSONObject:value options:0 error:nil] mutableCopy];
    [line appendBytes:"\n" length:1];
    [NSFileHandle.fileHandleWithStandardOutput writeData:line];
}

static void run(id application, SEL command) {
    Field *field = [Field new];
    IMKInputController *controller = ((id (*)(id, SEL, id, id, id))objc_msgSend)(
        [NSClassFromString(@"TLIMEController") alloc], @selector(initWithServer:delegate:client:), nil, nil, field);
    [controller activateServer:field];
    say(@{@"ready" : @YES});
    char *line = NULL;
    size_t capacity = 0;
    ssize_t length;
    while ((length = getline(&line, &capacity, stdin)) > 0) {
        @autoreleasepool {
            if (line[length - 1] == '\n') length--;
            field.text = [NSMutableString new];
            field.preedit = @"";
            // A line that starts with `?` asks for the candidates of its keys, which are then given up.
            if (line[0] == '?') {
                say(@{@"candidates" : candidates(controller, field, line + 1, length - 1), @"left" : field.preedit});
                continue;
            }
            NSMutableArray *times = [NSMutableArray new];
            void (^timed)(unichar) = ^(unichar key) {
                uint64_t start = clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
                press(controller, field, key);
                [times addObject:@((clock_gettime_nsec_np(CLOCK_UPTIME_RAW) - start) / 1000.0)];
            };
            for (ssize_t i = 0; i < length; i++) timed(line[i]);
            NSString *shown = field.preedit;
            int presses = 0;
            // It looks a word up when the confirm key comes, so that key is timed too.
            while (field.preedit.length && presses < CONFIRM_LIMIT) {
                timed(' ');
                presses++;
            }
            say(@{@"output" : field.text, @"left" : field.preedit, @"shown" : shown, @"presses" : @(presses), @"key_us" : times});
        }
    }
    exit(0);
}

static id itself(id self, SEL command) { return self; }
static id no_server(id self, SEL command) { return [NoServer alloc]; }
static BOOL yes(id self, SEL command) { return YES; }
static void nothing(id self, SEL command) {}

static void replace(Class owner, NSString *method, IMP with) {
    Method found = class_getInstanceMethod(owner, NSSelectorFromString(method));
    if (!found) {
        fprintf(stderr, "no %s; is this another version of the app?\n", method.UTF8String);
        exit(1);
    }
    method_setImplementation(found, with);
}

__attribute__((constructor)) static void take_over(void) {
    replace(NSApplication.class, @"run", (IMP)run);
    replace(NSWindow.class, @"orderFront:", (IMP)nothing);  // the candidate window is laid out, not shown
    class_addMethod(object_getClass(IMKServer.class), @selector(alloc), (IMP)no_server, "@@:");
    replace(IMKInputController.class, @"initWithServer:delegate:client:", (IMP)itself);
    Class sources = object_getClass(NSClassFromString(@"OVInputSourceHelper"));
    for (NSString *method in @[ @"registerInputSource:", @"inputSourceEnabled:", @"enableInputSource:" ]) replace(sources, method, (IMP)yes);
}
