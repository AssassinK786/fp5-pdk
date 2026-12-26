module toy_seq (input clk, input d, input e, output q, output ql);
  wire n1, n2, q1;
  BUFX2 u0 (.A(d), .Y(n1));
  DFFPOSX1 u1 (.CLK(clk), .D(n1), .Q(q1));
  INVX1 u2 (.A(q1), .Y(n2));
  LATCHX1 u3 (.CLK(e), .D(n2), .Q(ql));
  BUFX2 u4 (.A(q1), .Y(q));
endmodule
