txn withdraw(amount) {
    if amount >= 0 then {
        t := read(0);
        if t >= amount then {
            write(0, t - amount)
        } else skip
    } else skip
}

txn deposit(amount) {
    if amount >= 0 then {
        t := read(0);
        write(0, t + amount)
        } else skip
}
