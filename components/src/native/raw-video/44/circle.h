/* Read once at capture startup. Padded lanes preserve the original codec semantics. */
static void calibrated_circle(unsigned char bits[][MASK_STRIDE], unsigned eye) {
    memset(bits, 255, MASK_ROWS * MASK_STRIDE);
    const char *setting = getenv("OPENX6_RAW_CENTERS");
    double x[2], y[2];
    char trailing;
    if (!setting || sscanf(setting, "%lf,%lf,%lf,%lf%c", &x[0], &y[0], &x[1], &y[1], &trailing) != 4) return;
    double cx = x[eye], cy = y[eye];
    if (!isfinite(cx) || !isfinite(cy) || fabs(cx - IMAGE_SIZE/2.) >= IMAGE_SIZE/10. || fabs(cy - IMAGE_SIZE/2.) >= IMAGE_SIZE/10.) return;
    for (int row=0; row<IMAGE_SIZE; row++) {
        double dy=row-cy, chord2=MASK_RADIUS*(double)MASK_RADIUS-dy*dy;
        if (chord2<0) { memset(bits[row], 0, IMAGE_SIZE/8); continue; }
        double half=sqrt(chord2);
        int first=(int)fmax(0,ceil(cx-half)), last=(int)fmin(IMAGE_SIZE-1,floor(cx+half));
        if (last<first) { memset(bits[row],0,IMAGE_SIZE/8); continue; }
        memset(bits[row],0,first/8);
        bits[row][first/8] &= (unsigned char)(255u << (first%8));
        bits[row][last/8] &= (unsigned char)(255u >> (7-last%8));
        memset(bits[row]+last/8+1,0,IMAGE_SIZE/8-1-last/8);
    }
}
