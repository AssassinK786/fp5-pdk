module toy (input a, input b, output y, output z);
  wire n1, n2, hi, lo;
  NAND2X1 u1 (.A(a), .B(b), .Y(n1));
  INVX2 u2 (.A(n1), .Y(n2));
  BUFX2 u3 (.A(n2), .Y(y));
  NOR2X1 u4 (.A(a), .B(hi), .Y(z));
  TIEHI u5 (.Y(hi));
endmodule
