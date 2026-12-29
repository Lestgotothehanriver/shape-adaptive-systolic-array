// Resident operand experiment. 1<=M<=16, 1<=K,N<=128.
// Load while idle, keep layout and dimensions stable through done.
// Each of four banks has a single synchronous 32-bit port.
module banked #(parameter KIND=1)(
    input wire clk, reset, start, stripe3, force_fixed,
    input wire [15:0] m,n, input wire [17:0] k,
    input wire load, input wire [1:0] bank,
    input wire [11:0] addr, input wire [31:0] word_in,
    input wire out_ready,
    output wire done, out_valid, output wire [15:0] out_row,out_col,
    output wire [3:0] keep, output wire [127:0] data_out,
    output wire replay, accepted
);
    wire ready, split, busy;
    wire [15:0] y,x;
    wire [17:0] inner;
    reg valid, second;
    reg [127:0] packet;
    engine #(KIND) core(clk,reset,start,force_fixed,m,n,k,packet,valid,out_ready,
        ready,out_valid,busy,split,done,y,x,inner,out_row,out_col,keep,data_out);
    assign accepted=ready && valid;

    // Look ahead by one reduction index on the edge consuming a packet.
    wire issue=ready && (!valid || inner+18'd1<k);
    wire [6:0] z=inner[6:0]+{6'd0,valid};
    wire [5:0] g={1'b0,x[6:2]};
    wire [15:0] left_n=n-x;
    wire extra=split ? left_n>8 : m-y>4;
    function automatic [1:0] place(input [5:0] j);
        if (!stripe3) place={1'b1,j[0]};
        else case (j%3)
            0: place=2;
            1: place=3;
            default: place=1;
        endcase
    endfunction
    function automatic [11:0] weight(input [5:0] j);
        reg [5:0] block_id;
        begin
            block_id=stripe3 ? j/6'd3 : j/6'd2;
            weight={1'b0,block_id[3:0],z};
        end
    endfunction
    wire [1:0] b0=place(g), b1=place(g+1), bx=split ? place(g+2) : 2'd1;
    wire conflict=extra && (bx==b0 || (left_n>4 && bx==b1));
    assign replay=issue && second;
    reg [11:0] address[0:3];
    reg [3:0] enable;
    always @* begin
        enable=0;
        for (integer i=0;i<4;i=i+1) address[i]=0;
        if (issue && !second) begin
            enable[0]=1;
            address[0]={4'b1000,y[3],z};
            enable[b0]=1;
            address[b0]=weight(g);
            if (left_n>4) begin
                enable[b1]=1;
                address[b1]=weight(g+1);
            end
        end
        if (issue && extra && (!conflict || second)) begin
            enable[bx]=1;
            address[bx]=split ? weight(g+2) : {4'b1000,y[3],z};
        end
    end
    wire [31:0] data[0:3];
    for (genvar i=0;i<4;i=i+1) begin: banks
        reg [31:0] mem[0:4095];
        reg [31:0] q;
        always @(posedge clk)
            if (load && bank==i) mem[addr]<=word_in;
            else if (enable[i]) q<=mem[address[i]];
        assign data[i]=q;
    end
    // On a conflict, preserve the first three reads while fetching the fourth.
    reg [95:0] held;
    reg delayed;
    wire [95:0] first={left_n>4 ? data[b1] : 32'd0,data[b0],data[0]};
    wire [95:0] base=delayed ? held : first;
    always @* packet={base[95:32],extra ? data[bx] : 32'd0,base[31:0]};
    always @(posedge clk) begin
        if (reset) begin
            valid<=0;
            second<=0;
            delayed<=0;
        end else begin
            valid<=issue && (!conflict || second);
            second<=issue && conflict && !second;
            delayed<=second;
            if (second) held<=first;
        end
    end
endmodule
