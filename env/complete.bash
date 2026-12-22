#!/bin/bash
# env/complete.bash — TAB completion for `heimdall` (tab-complete). Sourced by heimdall_env.sh beside the shell functions, so
# every shell that loads Heimdall has it and nothing is installed; `quit` takes it out again.
#
# `heimdall cd`, `refresh` and `quit` are the shell function's own and are answered here. Everything else is the program's:
# `heimdall __complete CWORD WORD…` (framework/core/cli/completion.py) answers with the candidates one a line and a last line
# that starts with a colon, the directive: ":plain", ":nospace" (the candidates end in "/" and the word goes on),
# ":files:PATTERN" (this shell completes files and folders, the files by PATTERN; empty: all) or ":dirs".
#
# The words are rebuilt from COMP_LINE up to the cursor, split at whitespace alone: bash's COMP_WORDS is split at
# COMP_WORDBREAKS too (= and : among them), so `--set a=b` and `--state=ru` would arrive in pieces. A candidate is then
# cut back to the piece bash replaces, past the last = or : of the word that COMP_WORDBREAKS breaks at.

_heimdall_fill() {                              # COMPREPLY gets what the command it is given prints, a line each
    local line
    while IFS= read -r line; do COMPREPLY+=("$line"); done < <("$@" 2>/dev/null)
}

_heimdall_trim() {                             # COMPREPLY's words less what precedes bash's piece of the word "$1"
    local breaks="" lead i
    [[ $COMP_WORDBREAKS == *=* ]] && breaks+="="
    [[ $COMP_WORDBREAKS == *:* ]] && breaks+=":"
    [ -n "$breaks" ] || return 0
    lead=${1%"${1##*[$breaks]}"}
    [ -n "$lead" ] || return 0
    for i in "${!COMPREPLY[@]}"; do COMPREPLY[i]=${COMPREPLY[i]#"$lead"}; done
}

_heimdall() {
    local out directive line n cur cword
    local -a lines=() words=()
    COMPREPLY=()
    read -ra words <<< "${COMP_LINE:0:COMP_POINT}"
    [[ "${COMP_LINE:0:COMP_POINT}" =~ [[:space:]]$ || ${#words[@]} -eq 0 ]] && words+=("")   # past a space: a new word
    cword=$(( ${#words[@]} - 1 ))
    cur=${words[cword]}
    case "${words[1]-}" in
        refresh|quit) return 0 ;;
        cd)
            if [ "$cword" -eq 2 ]; then
                local work
                work=$(command heimdall u-env where --work 2>/dev/null) || return 0
                [ -d "$work/configs" ] && _heimdall_fill bash -c 'cd "$1" && compgen -d -- "$2"' _ "$work/configs" "$cur"
            elif [ "$cword" -eq 3 ]; then
                _heimdall_fill compgen -W "configs modules results records logs" -- "$cur"
            fi
            return 0 ;;
    esac
    out=$(command heimdall __complete "$cword" "${words[@]:1}" 2>/dev/null) || return 0
    while IFS= read -r line; do lines+=("$line"); done <<< "$out"
    n=${#lines[@]}
    [ "$n" -gt 0 ] || return 0
    directive=${lines[$((n - 1))]#:}
    unset "lines[$((n - 1))]"
    local path=$cur
    [[ $cur == --*=* ]] && path=${cur#*=}           # an option's value: the shell completes the part past its =
    case "$directive" in dirs|files:*) cur=$path ;; esac
    case "$directive" in
        nospace)
            type compopt >/dev/null 2>&1 && compopt -o nospace          # bash before 4 has no compopt: the space stays
            COMPREPLY=("${lines[@]}") ;;
        dirs)
            type compopt >/dev/null 2>&1 && compopt -o filenames
            _heimdall_fill compgen -d -- "$cur" ;;
        files:*)
            local pattern=${directive#files:} extglob=0
            type compopt >/dev/null 2>&1 && compopt -o filenames
            shopt -q extglob && extglob=1 || shopt -s extglob
            if [ -n "$pattern" ]; then                                   # the folders, then the files that match
                _heimdall_fill compgen -d -- "$cur"; _heimdall_fill compgen -f -X "!$pattern" -- "$cur"
            else
                _heimdall_fill compgen -f -- "$cur"                         # files and folders, each once
            fi
            [ "$extglob" -eq 1 ] || shopt -u extglob ;;
        *)
            COMPREPLY=("${lines[@]}") ;;
    esac
    _heimdall_trim "$cur"
    return 0
}

complete -F _heimdall heimdall
