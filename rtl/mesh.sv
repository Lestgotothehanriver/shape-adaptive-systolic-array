// All state advances together. The first product lands on the first feed edge.
module delay_lane #(parameter D=1)(
    input wire clk, clear, advance,
    input wire [7:0] x, output wire [7:0] y
);
    generate if (D==0) assign y=x;
    else begin
        reg [8*D-1:0] pipe;
        always @(posedge clk)
            if (clear) pipe<=0;
            else if (advance) pipe<=(pipe<<8) | {{(D-1)*8{1'b0}},x};
        assign y=pipe[8*D-1 -: 8];
    end endgenerate
endmodule

module mac_pe(
    input wire clk, clear, advance,
    input wire signed [7:0] west, north,
    output reg signed [7:0] east, south,
    output reg signed [31:0] acc
);
    wire signed [15:0] product=west*north;
    always @(posedge clk)
        if (clear) begin
            east<=0;
            south<=0;
            acc<=0;
        end else if (advance) begin
            east<=west;
            south<=north;
            acc<=acc+{{16{product[15]}},product};
        end
endmodule

module mesh #(parameter KIND=1)(
    input wire clk, clear, advance, split,
    input wire [159:0] packet,
    output wire [2047:0] sums
);
    wire [7:0] ordinary[0:7];
    wire [7:0] a[0:7][0:8];
    wire [7:0] b[0:8][0:7];
    wire [7:0] slab_b[0:7];
    genvar i,j;
    generate
        for (j=0;j<8;j=j+1) begin: columns
            delay_lane #(j) top_skew(clk,clear,advance,packet[64+8*j +: 8],b[0][j]);
            if (j<4)
                delay_lane #(j) low_skew(clk,clear,advance,packet[32+8*j +: 8],slab_b[j]);
            else if (KIND==2)
                delay_lane #(j) extra_skew(clk,clear,advance,packet[128+8*(j-4) +: 8],slab_b[j]);
            else assign slab_b[j]=0;
        end
        for (i=0;i<8;i=i+1) begin: rows
            delay_lane #(i) left_skew(clk,clear,advance,packet[8*i +: 8],ordinary[i]);
            if (i>=4) assign a[i][0]=split ? ordinary[i-4] : ordinary[i];
            else assign a[i][0]=ordinary[i];
            for (j=0;j<8;j=j+1) begin: cols
                wire [7:0] north;
                if (i==4) assign north=split ? slab_b[j] : b[i][j];
                else assign north=b[i][j];
                mac_pe pe(clk,clear,advance,a[i][j],north,a[i][j+1],b[i+1][j],
                          sums[(8*i+j)*32 +: 32]);
            end
        end
    endgenerate
endmodule
