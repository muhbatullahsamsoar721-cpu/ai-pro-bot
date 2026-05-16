#!/data/data/com.termux/files/usr/bin/bash

################################################################################
# G4F Launcher for Linux/Termux
# By jokukiller
# Version: 1.1.1
# 
# Works on:
# - Termux (Android)
# - Ubuntu/Debian
# - Arch Linux
# - Most Linux distros
################################################################################

# Colors for pretty output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
MAGENTA='\033[0;35m'
NC='\033[0m' # No Color

# Check for silent mode
SILENT_MODE=false
if [[ "$1" == "/silent" ]] || [[ "$1" == "-silent" ]] || [[ "$1" == "/s" ]] || [[ "$1" == "-s" ]]; then
    SILENT_MODE=true
fi

################################################################################
# Logging Functions
################################################################################

log() {
    echo -e "${GREEN}[G4F]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

success() {
    echo -e "${GREEN}[✓]${NC} $1"
}

################################################################################
# Environment Detection
################################################################################

detect_environment() {
    log "Detecting environment..."
    
    if [[ -n "$TERMUX_VERSION" ]]; then
        ENV_TYPE="termux"
        PKG_MANAGER="pkg"
        PYTHON_CMD="python"
        success "Detected: Termux on Android"
        info "Note: Termux installations may take 20-40 minutes due to compilation"
    elif [[ -f "/etc/debian_version" ]]; then
        ENV_TYPE="debian"
        PKG_MANAGER="apt"
        PYTHON_CMD="python3"
        success "Detected: Debian/Ubuntu-based Linux"
    elif [[ -f "/etc/arch-release" ]]; then
        ENV_TYPE="arch"
        PKG_MANAGER="pacman"
        PYTHON_CMD="python3"
        success "Detected: Arch-based Linux"
    elif [[ -f "/etc/redhat-release" ]]; then
        ENV_TYPE="redhat"
        PKG_MANAGER="yum"
        PYTHON_CMD="python3"
        success "Detected: RedHat/CentOS-based Linux"
    else
        ENV_TYPE="unknown"
        PKG_MANAGER="unknown"
        PYTHON_CMD="python3"
        warn "Unknown Linux distribution, will try standard commands"
    fi
    
    echo ""
}

################################################################################
# Python Installation
################################################################################

check_python() {
    # Check if python is installed (try both python and python3)
    if command -v python &> /dev/null; then
        PYTHON_CMD="python"
        return 0
    elif command -v python3 &> /dev/null; then
        PYTHON_CMD="python3"
        return 0
    else
        return 1
    fi
}

install_python() {
    log "=== PYTHON SETUP ==="
    
    if check_python; then
        success "Python already installed: $($PYTHON_CMD --version)"
        return 0
    fi

    log "Python not found. Installing..."
    
    case $PKG_MANAGER in
        pkg)
            # Termux
            log "Updating package lists..."
            pkg update -y || { error "Failed to update packages"; return 1; }
            
            log "Installing Python..."
            pkg install python -y || { error "Failed to install Python"; return 1; }
            PYTHON_CMD="python"
            ;;
            
        apt)
            # Debian/Ubuntu
            log "Updating package lists..."
            sudo apt update || { error "Failed to update packages"; return 1; }
            
            log "Installing Python..."
            sudo apt install python3 python3-pip -y || { error "Failed to install Python"; return 1; }
            PYTHON_CMD="python3"
            ;;
            
        pacman)
            # Arch
            log "Installing Python..."
            sudo pacman -Sy python python-pip --noconfirm || { error "Failed to install Python"; return 1; }
            PYTHON_CMD="python3"
            ;;
            
        yum)
            # RedHat/CentOS
            log "Installing Python..."
            sudo yum install python3 python3-pip -y || { error "Failed to install Python"; return 1; }
            PYTHON_CMD="python3"
            ;;
            
        *)
            error "Unknown package manager. Please install Python manually:"
            info "  Termux: pkg install python"
            info "  Ubuntu: sudo apt install python3"
            info "  Arch: sudo pacman -S python"
            return 1
            ;;
    esac
    
    # Verify installation
    if check_python; then
        success "Python installed successfully: $($PYTHON_CMD --version)"
        return 0
    else
        error "Python installation verification failed"
        return 1
    fi
}

################################################################################
# Build Dependencies (Termux-specific)
################################################################################

install_build_dependencies() {
    if [[ "$ENV_TYPE" != "termux" ]]; then
        return 0  # Skip on regular Linux
    fi
    
    log "=== TERMUX BUILD DEPENDENCIES ==="
    info "Installing compilers and libraries (this may take a few minutes)..."
    
    # Install essential build tools
    local deps="rust clang make libxml2 libxslt libjpeg-turbo libpng"
    
    for dep in $deps; do
        if ! pkg list-installed 2>/dev/null | grep -q "^${dep}/"; then
            log "Installing $dep..."
            pkg install -y $dep 2>/dev/null || warn "Failed to install $dep (may not be critical)"
        else
            info "$dep already installed"
        fi
    done
    
    success "Build dependencies ready"
    echo ""
}

################################################################################
# Pip Installation
################################################################################

check_pip() {
    $PYTHON_CMD -m pip --version &> /dev/null
    return $?
}

install_pip() {
    log "=== PIP INSTALLATION ==="
    
    if check_pip; then
        success "pip already installed"
        log "Upgrading pip..."
        $PYTHON_CMD -m pip install --upgrade pip --quiet
        return 0
    fi

    log "Installing pip..."
    
    # Try ensurepip first (built-in)
    if $PYTHON_CMD -m ensurepip --upgrade 2>/dev/null; then
        success "pip installed via ensurepip"
    else
        # Fall back to get-pip.py
        log "Downloading get-pip.py..."
        
        if command -v curl &> /dev/null; then
            curl -fsSL https://bootstrap.pypa.io/get-pip.py -o get-pip.py || { error "Failed to download get-pip.py"; return 1; }
        elif command -v wget &> /dev/null; then
            wget -q https://bootstrap.pypa.io/get-pip.py || { error "Failed to download get-pip.py"; return 1; }
        else
            error "Neither curl nor wget available. Cannot download get-pip.py"
            return 1
        fi
        
        log "Running pip installer..."
        $PYTHON_CMD get-pip.py || { error "Failed to install pip"; rm -f get-pip.py; return 1; }
        rm -f get-pip.py
        success "pip installed successfully"
    fi
    
    # Verify installation
    if check_pip; then
        success "pip is ready: $($PYTHON_CMD -m pip --version)"
        return 0
    else
        error "pip installation verification failed"
        return 1
    fi
}

################################################################################
# G4F Installation
################################################################################

check_g4f() {
    $PYTHON_CMD -c "import g4f" 2>/dev/null
    return $?
}

install_g4f() {
    log "=== G4F INSTALLATION ==="
    
    if check_g4f; then
        success "g4f already installed"
        log "Checking for updates..."
        $PYTHON_CMD -m pip install -U g4f --quiet 2>/dev/null
        success "g4f is up to date!"
        return 0
    fi

    local choice
    
    if [[ "$SILENT_MODE" == true ]]; then
        # Silent mode: Install full version automatically
        choice=1
        info "Installing g4f[all] (full installation) - silent mode"
    else
        # Interactive mode: Ask user
        echo ""
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        echo "Choose installation type:"
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        echo ""
        echo "  ${GREEN}1)${NC} Full installation (g4f[all])"
        echo "     • All features and extras"
        echo "     • ~600MB download"
        if [[ "$ENV_TYPE" == "termux" ]]; then
            echo "     • ${YELLOW}20-40 minutes on Termux${NC}"
        else
            echo "     • 4-5 minutes"
        fi
        echo ""
        echo "  ${CYAN}2)${NC} Optimized installation (g4f[slim]) ${YELLOW}[RECOMMENDED]${NC}"
        echo "     • API + GUI + providers"
        echo "     • Skips markdown converters"
        echo "     • ~150MB download"
        if [[ "$ENV_TYPE" == "termux" ]]; then
            echo "     • ${YELLOW}10-20 minutes on Termux${NC}"
        else
            echo "     • 1-2 minutes"
        fi
        echo ""
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        
        read -p "Enter choice [1 or 2]: " choice
    fi

    log "Installing build tools..."
    $PYTHON_CMD -m pip install setuptools wheel --quiet 2>/dev/null
    
    if [[ "$ENV_TYPE" == "termux" ]]; then
        warn "Termux compilation started - this will take a while!"
        info "Your phone may get warm - this is normal"
        info "You can check progress with: top"
        echo ""
    fi
    
    case $choice in
        1)
            log "Installing g4f[all] (full installation)..."
            if [[ "$ENV_TYPE" == "termux" ]]; then
                info "This may take 20-40 minutes on Termux (~600MB)..."
            else
                info "This may take 5-10 minutes (~600MB)..."
            fi
            
            if $PYTHON_CMD -m pip install "g4f[all]" --prefer-binary 2>&1 | tee /tmp/g4f_install.log | grep -E "(Downloading|Installing|Building|Successfully)"; then
                success "Installation completed!"
            else
                warn "Full installation had issues, trying base installation..."
                $PYTHON_CMD -m pip install g4f --prefer-binary || { 
                    error "g4f installation failed"
                    error "Check /tmp/g4f_install.log for details"
                    return 1
                }
            fi
            ;;
            
        2)
            log "Installing g4f[slim] (optimized installation)..."
            if [[ "$ENV_TYPE" == "termux" ]]; then
                info "This may take 10-20 minutes on Termux (~150MB)..."
            else
                info "This may take 1-2 minutes (~150MB)..."
            fi
            
            if $PYTHON_CMD -m pip install "g4f[slim]" --prefer-binary 2>&1 | tee /tmp/g4f_install.log | grep -E "(Downloading|Installing|Building|Successfully)"; then
                success "Installation completed!"
            else
                warn "Slim installation had issues, trying base installation..."
                $PYTHON_CMD -m pip install g4f --prefer-binary || {
                    error "g4f installation failed"
                    error "Check /tmp/g4f_install.log for details"
                    return 1
                }
            fi
            ;;
            
        *)
            error "Invalid choice. Defaulting to optimized installation..."
            $PYTHON_CMD -m pip install "g4f[slim]" --prefer-binary || {
                warn "Trying base installation..."
                $PYTHON_CMD -m pip install g4f --prefer-binary || return 1
            }
            ;;
    esac
    
    success "g4f installed successfully!"
    return 0
}

################################################################################
# Installation Verification
################################################################################

verify_installation() {
    log "=== VERIFYING INSTALLATION ==="
    
    if ! $PYTHON_CMD -c "import g4f" 2>/dev/null; then
        error "G4F module not found - installation failed!"
        
        # Show installation log if available
        if [[ -f "/tmp/g4f_install.log" ]]; then
            warn "Installation log:"
            tail -20 /tmp/g4f_install.log
        fi
        
        # Try emergency installation
        warn "Attempting emergency installation..."
        $PYTHON_CMD -m pip install g4f --prefer-binary --force-reinstall --no-cache-dir
        
        if ! $PYTHON_CMD -c "import g4f" 2>/dev/null; then
            error "Emergency installation also failed!"
            
            # Try one more time with basic g4f
            warn "Trying basic installation without extras..."
            $PYTHON_CMD -m pip uninstall g4f -y 2>/dev/null
            $PYTHON_CMD -m pip install g4f --prefer-binary --no-deps
            
            if ! $PYTHON_CMD -c "import g4f" 2>/dev/null; then
                error "All installation attempts failed!"
                return 1
            fi
        fi
    fi
    
    # Test if CLI module is available
    if ! $PYTHON_CMD -c "from g4f.cli import api" 2>/dev/null; then
        warn "CLI module may not be fully available, but core g4f is installed"
        # This is not fatal - the user might have a minimal installation
    fi
    
    success "G4F installation verified successfully!"
    return 0
}

################################################################################
# FFmpeg Installation
################################################################################

check_ffmpeg() {
    command -v ffmpeg &> /dev/null
    return $?
}

install_ffmpeg() {
    log "=== FFMPEG INSTALLATION ==="
    
    if check_ffmpeg; then
        success "ffmpeg already installed"
        return 0
    fi

    local install_ff="y"
    
    if [[ "$SILENT_MODE" == true ]]; then
        # Silent mode: Auto-install
        info "Installing ffmpeg automatically (silent mode)..."
    else
        # Interactive mode: Ask user
        echo ""
        info "ffmpeg is optional and enables audio processing features."
        info "Most g4f features work perfectly without it."
        echo ""
        read -p "Install ffmpeg? [y/N]: " install_ff
    fi
    
    if [[ ! "$install_ff" =~ ^[Yy]$ ]] && [[ "$SILENT_MODE" == false ]]; then
        info "Skipping ffmpeg installation (optional)"
        info "g4f will work fine without it!"
        return 0
    fi

    log "Installing ffmpeg..."
    
    case $PKG_MANAGER in
        pkg)
            pkg install ffmpeg -y || { warn "ffmpeg installation failed (optional)"; return 0; }
            ;;
        apt)
            sudo apt install ffmpeg -y || { warn "ffmpeg installation failed (optional)"; return 0; }
            ;;
        pacman)
            sudo pacman -S ffmpeg --noconfirm || { warn "ffmpeg installation failed (optional)"; return 0; }
            ;;
        yum)
            sudo yum install ffmpeg -y || { warn "ffmpeg installation failed (optional)"; return 0; }
            ;;
        *)
            warn "Cannot install ffmpeg automatically. Install manually if needed."
            return 0
            ;;
    esac
    
    if check_ffmpeg; then
        success "ffmpeg installed successfully!"
    else
        warn "ffmpeg installation may have failed (optional component)"
    fi
    
    return 0
}

################################################################################
# Create Launcher Shortcut
################################################################################

create_launcher() {
    log "=== CREATING LAUNCHER ==="
    
    local launcher_path
    
    if [[ "$ENV_TYPE" == "termux" ]]; then
        launcher_path="$HOME/g4f-start"
    else
        launcher_path="$HOME/.local/bin/g4f-start"
        mkdir -p "$HOME/.local/bin"
    fi
    
    cat > "$launcher_path" << 'LAUNCHER_EOF'
#!/bin/bash
# G4F Server Launcher

echo "Starting G4F server..."
echo ""
echo "API Endpoints:"
echo "  - POST http://localhost:8080/v1/chat/completions"
echo "  - POST http://localhost:8080/v1/completions"
echo "  - GET  http://localhost:8080/v1/models"
echo ""
echo "Web Interface:"
echo "  - http://localhost:8080/chat/"
echo ""
echo "Press CTRL+C to stop the server"
echo ""

# Detect python command
if command -v python &> /dev/null; then
    PYTHON_CMD="python"
else
    PYTHON_CMD="python3"
fi

# Start server
$PYTHON_CMD -m g4f.cli api --port 8080
LAUNCHER_EOF

    chmod +x "$launcher_path"
    
    success "Launcher created: $launcher_path"
    
    if [[ "$ENV_TYPE" == "termux" ]]; then
        info "Run anytime with: ~/g4f-start"
    else
        info "You may need to add ~/.local/bin to your PATH"
        info "Add this to your ~/.bashrc or ~/.zshrc:"
        info "  export PATH=\"\$HOME/.local/bin:\$PATH\""
    fi
    
    return 0
}

################################################################################
# Run G4F Server
################################################################################

run_server() {
    log "=== STARTING SERVER ==="
    echo ""
    
    success "Installation complete!"
    echo ""
    
    log "API Endpoints:"
    echo "  ${CYAN}→${NC} POST http://localhost:8080/v1/chat/completions"
    echo "  ${CYAN}→${NC} POST http://localhost:8080/v1/completions"
    echo "  ${CYAN}→${NC} GET  http://localhost:8080/v1/models"
    echo ""
    
    log "Web Interface:"
    echo "  ${CYAN}→${NC} http://localhost:8080/chat/"
    echo ""
    
    if [[ "$ENV_TYPE" == "termux" ]]; then
        info "Open your phone's browser and go to: http://localhost:8080/chat/"
    fi
    
    echo ""
    info "Press CTRL+C to stop the server"
    echo ""
    
    # Wait a moment
    sleep 2
    
    log "Starting g4f server..."
    echo ""
    
    # Start the server
    $PYTHON_CMD -m g4f.cli api --port 8080
}

################################################################################
# Main Installation Process
################################################################################

main() {
    # Clear screen for clean output
    clear
    
    # Banner
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  ${CYAN}G4F Launcher for Linux/Termux${NC}"
    echo "  ${GREEN}By jokukiller${NC}"
    echo "  Version 1.1.1"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    
    if [[ "$SILENT_MODE" == true ]]; then
        info "Running in SILENT mode - automated installation"
        echo ""
    fi
    
    # Detect environment
    detect_environment
    
    # Install build dependencies (Termux only)
    if [[ "$ENV_TYPE" == "termux" ]]; then
        install_build_dependencies
    fi
    
    # Install Python
    if ! install_python; then
        error "Python installation failed. Exiting."
        exit 1
    fi
    echo ""
    
    # Install pip
    if ! install_pip; then
        error "pip installation failed. Exiting."
        exit 1
    fi
    echo ""
    
    # Install g4f
    if ! install_g4f; then
        error "g4f installation failed. Exiting."
        exit 1
    fi
    echo ""
    
    # Verify installation
    if ! verify_installation; then
        error "Installation verification failed. Exiting."
        exit 1
    fi
    echo ""
    
    # Install ffmpeg (optional)
    install_ffmpeg
    echo ""
    
    # Create launcher shortcut
    create_launcher
    echo ""
    
    # Success message
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    success "INSTALLATION COMPLETE!"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    
    if [[ "$SILENT_MODE" == true ]]; then
        # Silent mode: Exit without starting server
        info "Silent mode: Exiting without starting server"
        info "To start server, run: ./$(basename "$0")"
        echo ""
        exit 0
    else
        # Interactive mode: Start server
        info "Starting server in 3 seconds..."
        info "Or press CTRL+C to exit without starting"
        sleep 3
        echo ""
        
        run_server
    fi
}

################################################################################
# Run Main
################################################################################

main
