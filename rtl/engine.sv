// KIND 0 fixed, 1 shared 128-bit input, 2 optional 160-bit input.
// Positive dimensions only. Request coordinates drive an external packed stream.
// A start is accepted in IDLE. Done pulses at the last accepted output beat.
module engine #(parameter KIND=1)(
    input wire clk, reset, start, force_fixed,
    input wire [15:0] m, n, input wire [17:0] k,
    input wire [(KIND==2 ? 160 : 128)-1:0] data_in,
    input wire in_valid, out_ready,
    output wire in_ready, out_valid, busy, split,
    output reg done,
    output reg [15:0] row0, col0,
    output reg [17:0] inner,
    output wire [15:0] out_row, out_col,
    output wire [3:0] keep,
    output wire [127:0] data_out
);
    localparam IDLE=0, CLEAR=1, FEED=2, FLUSH=3, EMIT=4;
    reg [2:0] state;
    reg [15:0] rows_left, columns_left, total_n;
    reg [17:0] depth;
    reg compatible;
    reg [3:0] drain, r;
    reg [1:0] group_id;
    // Sample the decision on the existing clear edge, before data arrives.
    reg split_q;
    always @(posedge clk)
        if (reset) split_q<=0;
        else if (state==CLEAR) split_q<=!compatible && rows_left<=4 && total_n>8;
    assign split=(KIND!=0) && split_q;
    wire [4:0] width=split ? (KIND==2 ? 16 : 12) : 8;
    wire [3:0] u=rows_left>=8 ? 8 : rows_left[3:0];
    wire [4:0] v=columns_left>={11'd0,width} ? width : columns_left[4:0];
    // Both mappings have an upper slab of width eight. No mode input here.
    wire [3:0] tail=u+(columns_left>=8 ? 4'd8 : columns_left[3:0])-4'd2;
    assign busy=state!=IDLE;
    assign in_ready=state==FEED;
    assign out_valid=state==EMIT;
    wire advance=(in_ready && in_valid) || state==FLUSH;
    wire [159:0] extended_word;
    generate if (KIND==2) assign extended_word=data_in;
    else assign extended_word={32'd0,data_in}; endgenerate
    wire [2047:0] sums;
    mesh #(KIND) fabric(clk,state==CLEAR,advance,split,
                        in_ready ? extended_word : 160'd0,sums);

    // A group of four consecutive outputs is one beat.
    wire [2:0] physical_row=r[2:0] | {group_id[1],2'b00};
    wire [3:0] word_index={physical_row,group_id[0]};
    assign data_out=sums[128*word_index +: 128];
    wire [4:0] offset={1'b0,group_id,2'b00};
    assign out_row=row0+{12'd0,r};
    assign out_col=col0+{11'd0,offset};
    assign keep={v>offset+3,v>offset+2,v>offset+1,1'b1};

    always @(posedge clk) begin
        done<=0;
        if (reset) begin
            state<=IDLE;
            inner<=0;
            row0<=0;
            col0<=0;
            rows_left<=0;
            columns_left<=0;
            total_n<=0;
            depth<=0;
            compatible<=1;
            r<=0;
            group_id<=0;
            drain<=0;
        end else case (state)
            IDLE: if (start) begin
                rows_left<=m;
                total_n<=n;
                columns_left<=n;
                depth<=k;
                compatible<=force_fixed;
                row0<=0;
                col0<=0;
                state<=CLEAR;
            end
            CLEAR: begin
                inner<=0;
                r<=0;
                group_id<=0;
                drain<=tail;
                state<=FEED;
            end
            FEED: if (in_valid) begin
                if (inner==depth-1'b1) state<=drain==0 ? EMIT : FLUSH;
                else inner<=inner+1'b1;
            end
            FLUSH: begin
                drain<=drain-1'b1;
                if (drain==1) state<=EMIT;
            end
            EMIT: if (out_ready) begin
                if (offset+4<v) group_id<=group_id+1'b1;
                else begin
                    group_id<=0;
                    if (r+1'b1<u) r<=r+1'b1;
                    else if (columns_left>{11'd0,width}) begin
                        columns_left<=columns_left-{11'd0,width};
                        col0<=col0+{11'd0,width};
                        state<=CLEAR;
                    end else if (rows_left>8) begin
                        rows_left<=rows_left-8;
                        row0<=row0+8;
                        columns_left<=total_n;
                        col0<=0;
                        state<=CLEAR;
                    end else begin
                        state<=IDLE;
                        done<=1;
                    end
                end
            end
            default: state<=IDLE;
        endcase
    end
endmodule
