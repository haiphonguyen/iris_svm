// tb_util.vh: shared helpers for the self-checking testbenches.
// Included inside a testbench module with `include (L6.33).
// Every testbench ends by calling report(), which prints one line:
//   PASS: <name> <n> checks, 0 errors      or      FAIL: <name> <n> checks, <e> errors
// sim/run_all.py looks for exactly these words.

integer n_checks;
integer n_errors;
initial begin
    n_checks = 0;
    n_errors = 0;
end

// Compare two values (up to 128 bits). Pass both with the same width and sign.
task check;
    input [127:0]  got;
    input [127:0]  exp;
    input [8*40:1] what;
    begin
        n_checks = n_checks + 1;
        if (got !== exp) begin
            n_errors = n_errors + 1;
            if (n_errors <= 20)
                $display("ERROR t=%0t %0s: got %0h expected %0h", $time, what, got, exp);
        end
    end
endtask

task report;
    input [8*24:1] name;
    begin
        if (n_errors == 0 && n_checks > 0)
            $display("PASS: %0s %0d checks, %0d errors", name, n_checks, n_errors);
        else
            $display("FAIL: %0s %0d checks, %0d errors", name, n_checks, n_errors);
    end
endtask
