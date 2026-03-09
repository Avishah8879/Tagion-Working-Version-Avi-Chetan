# Use either wget or curl to download the checkpoints
if command -v wget &> /dev/null; then
    CMD="wget"
elif command -v curl &> /dev/null; then
    CMD="curl -L"
else
    echo "Please install wget or curl to download the checkpoints."
    exit 1
fi

# Define the URLs for SAM 2.1 checkpoints
SAM2p1_BASE_URL="https://dl.fbaipublicfiles.com/segment_anything_2/072824"
sam2_hiera_large="${SAM2p1_BASE_URL}/sam2_hiera_large.pt"
sam2p1_hiera_s_url="${SAM2p1_BASE_URL}/sam2.1_hiera_small.pt"
sam2p1_hiera_b_plus_url="${SAM2p1_BASE_URL}/sam2.1_hiera_base_plus.pt"
sam2p1_hiera_l_url="${SAM2p1_BASE_URL}/sam2.1_hiera_large.pt"
# https://dl.fbaipublicfiles.com/segment_anything_2/072824/sam2_hiera_large.pt

CHECKPOINT_DIR="checkpoints"
mkdir -p "$CHECKPOINT_DIR"

# Tải xuống các checkpoint SAM 2.1
if [ "$CMD" = "wget" ]; then
    echo "Downloading sam2_hiera_large.pt checkpoint..."
    $CMD -P "$CHECKPOINT_DIR" "$sam2_hiera_large" || { echo "Failed to download checkpoint from $sam2_hiera_large"; exit 1; }
    
    # echo "Downloading sam2.1_hiera_small.pt checkpoint..."
    # $CMD -P "$CHECKPOINT_DIR" "$sam2p1_hiera_s_url" || { echo "Failed to download checkpoint from $sam2p1_hiera_s_url"; exit 1; }

    # echo "Downloading sam2.1_hiera_base_plus.pt checkpoint..."
    # $CMD -P "$CHECKPOINT_DIR" "$sam2p1_hiera_b_plus_url" || { echo "Failed to download checkpoint from $sam2p1_hiera_b_plus_url"; exit 1; }

    # echo "Downloading sam2.1_hiera_large.pt checkpoint..."
    # $CMD -P "$CHECKPOINT_DIR" "$sam2p1_hiera_l_url" || { echo "Failed to download checkpoint from $sam2p1_hiera_l_url"; exit 1; }
    
else
    echo "Downloading sam2.1_hiera_tiny.pt checkpoint..."
    $CMD "$sam2_hiera_large" -o "$CHECKPOINT_DIR/sam2_hiera_large.pt" || { echo "Failed to download checkpoint from $sam2_hiera_large"; exit 1; }

    # echo "Downloading sam2.1_hiera_small.pt checkpoint..."
    # $CMD "$sam2p1_hiera_s_url" -o "$CHECKPOINT_DIR/sam2.1_hiera_small.pt" || { echo "Failed to download checkpoint from $sam2p1_hiera_s_url"; exit 1; }

    # echo "Downloading sam2.1_hiera_base_plus.pt checkpoint..."
    # $CMD "$sam2p1_hiera_b_plus_url" -o "$CHECKPOINT_DIR/sam2.1_hiera_base_plus.pt" || { echo "Failed to download checkpoint from $sam2p1_hiera_b_plus_url"; exit 1; }

    # echo "Downloading sam2.1_hiera_large.pt checkpoint..."
    # $CMD "$sam2p1_hiera_l_url" -o "$CHECKPOINT_DIR/sam2.1_hiera_large.pt" || { echo "Failed to download checkpoint from $sam2p1_hiera_l_url"; exit 1; }
fi

echo "All checkpoints are downloaded successfully."
