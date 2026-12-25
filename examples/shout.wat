;; 別々のメモリを持つ 2 つのコンポーネントが文字列を受け渡し、WASI 0.3 のストリームで標準出力へ書く。
(component
  (import "wasi:cli/types@0.3.2" (instance $types
    (type $e (enum "io" "illegal-byte-sequence" "pipe"))
    (export "error-code" (type (eq $e)))))
  (alias export $types "error-code" (type $error))
  (import "wasi:cli/stdout@0.3.2" (instance $stdout
    (alias outer 1 $error (type $e))
    (export "error-code" (type $error (eq $e)))
    (type $bytes (stream u8))
    (type $end (future (result (error $error))))
    (export "write-via-stream" (func (param "data" $bytes) (result $end)))))

  ;; 渡された文字列を大文字にし、"!\n" を付けて返す。
  (component $upper
    (core module $m
      (memory (export "memory") 1)
      (global $top (mut i32) (i32.const 1024))
      (func (export "realloc") (param i32 i32 i32 i32) (result i32)
        (global.get $top)
        (global.set $top (i32.add (global.get $top) (local.get 3))))
      (func (export "shout") (param $p i32) (param $n i32) (result i32)
        (local $i i32) (local $c i32)
        (block $done (loop $next
          (br_if $done (i32.ge_u (local.get $i) (local.get $n)))
          (local.set $c (i32.load8_u (i32.add (local.get $p) (local.get $i))))
          (if (i32.lt_u (i32.sub (local.get $c) (i32.const 97)) (i32.const 26))
            (then (i32.store8 (i32.add (local.get $p) (local.get $i)) (i32.sub (local.get $c) (i32.const 32)))))
          (local.set $i (i32.add (local.get $i) (i32.const 1)))
          (br $next)))
        (i32.store16 (i32.add (local.get $p) (local.get $n)) (i32.const 0x0a21))
        (i32.store (i32.const 0) (local.get $p))
        (i32.store (i32.const 4) (i32.add (local.get $n) (i32.const 2)))
        (i32.const 0)))
    (core instance $i (instantiate $m))
    (func (export "shout") (param "text" string) (result string)
      (canon lift (core func $i "shout") (memory (core memory $i "memory")) (realloc (core func $i "realloc")))))

  (component $main
    (import "shout" (func $shout (param "text" string) (result string)))
    (type $e (enum "io" "illegal-byte-sequence" "pipe"))
    (import "error-code" (type $error (eq $e)))
    (type $bytes (stream u8))
    (type $end (future (result (error $error))))
    (import "write" (func $write (param "data" $bytes) (result $end)))
    (core module $libc
      (memory (export "memory") 1)
      (global $top (mut i32) (i32.const 1024))
      (func (export "realloc") (param i32 i32 i32 i32) (result i32)
        (global.get $top)
        (global.set $top (i32.add (global.get $top) (local.get 3)))))
    (core instance $libc (instantiate $libc))
    (core func $shout-core (canon lower (func $shout) (memory (core memory $libc "memory")) (realloc (core func $libc "realloc"))))
    (core func $write-core (canon lower (func $write)))
    (core func $new (canon stream.new $bytes))
    (core func $put (canon stream.write $bytes (memory (core memory $libc "memory"))))
    (core func $close (canon stream.drop-writable $bytes))
    (core func $get (canon future.read $end (memory (core memory $libc "memory"))))
    (core func $drop (canon future.drop-readable $end))
    (core module $m
      (import "host" "shout" (func $shout (param i32 i32 i32)))
      (import "host" "write" (func $write (param i32) (result i32)))
      (import "host" "new" (func $new (result i64)))
      (import "host" "put" (func $put (param i32 i32 i32) (result i32)))
      (import "host" "close" (func $close (param i32)))
      (import "host" "get" (func $get (param i32 i32) (result i32)))
      (import "host" "drop" (func $drop (param i32)))
      (import "libc" "memory" (memory 1))
      (data (i32.const 16) "hello, component model")
      (func (export "run") (result i32) (local $ends i64) (local $out i32) (local $end i32)
        (call $shout (i32.const 16) (i32.const 22) (i32.const 0))
        ;; 下位 32 ビットが読む端、上位 32 ビットが書く端。読む端を標準出力に渡す。
        (local.set $ends (call $new))
        (local.set $out (i32.wrap_i64 (i64.shr_u (local.get $ends) (i64.const 32))))
        (local.set $end (call $write (i32.wrap_i64 (local.get $ends))))
        (drop (call $put (local.get $out) (i32.load (i32.const 0)) (i32.load (i32.const 4))))
        (call $close (local.get $out))
        ;; 書き終わりを待ち、成否をそのまま返す。
        (drop (call $get (local.get $end) (i32.const 64)))
        (call $drop (local.get $end))
        (i32.load8_u (i32.const 64))))
    (core instance $i (instantiate $m
      (with "libc" (instance $libc))
      (with "host" (instance
        (export "shout" (func $shout-core)) (export "write" (func $write-core)) (export "new" (func $new))
        (export "put" (func $put)) (export "close" (func $close)) (export "get" (func $get)) (export "drop" (func $drop))))))
    (func (export "run") async (result (result)) (canon lift (core func $i "run"))))

  (instance $u (instantiate $upper))
  (instance $app (instantiate $main
    (with "shout" (func $u "shout"))
    (with "error-code" (type $error))
    (with "write" (func $stdout "write-via-stream"))))
  (instance $run (export "run" (func $app "run")))
  (export "wasi:cli/run@0.3.2" (instance $run)))
