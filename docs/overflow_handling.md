# Signed range and capacity checks

The signed candidate for bit zero is p + 2(x − p). The encoder admits it only
when that integer lies in [0,254]. Both bit values therefore fit [0,255].
Overflow and underflow candidates remain unchanged and their map entries are
clear. The decoder validates recovered range before conversion to uint8.
The caller's cover is unchanged on rejection.

For example, x = p = 255 cannot safely carry an arbitrary bit under this
bound. A constant 255 cover may have no user-byte capacity. A target with
x = p = 0 can carry either bit. Capacity rounds down to whole bytes.
Version 1 accepts byte payloads, including empty payloads.
