# Step 4, level 1: breakpoints on every static write site of ctx->buf / ->index / ->blen (struct cr_buf_ctx)
# plus the crash statement. Each hit prints the values involved and the top of the call stack.
set pagination off
set confirm off
set print frame-arguments scalars

break sendf.c:1374
commands
  silent
  printf "\n[W] sendf.c:1374 Curl_creader_set_buf  ctx->blen = blen   blen=%lu  buf=%p\n", blen, buf
  bt 4
  continue
end
break sendf.c:1373
commands
  silent
  printf "\n[W] sendf.c:1373 Curl_creader_set_buf  ctx->buf = buf\n"
  continue
end
break sendf.c:1375
commands
  silent
  printf "\n[W] sendf.c:1375 Curl_creader_set_buf  ctx->index = 0\n"
  continue
end
break sendf.c:1342
commands
  silent
  printf "\n[W] sendf.c:1342 cr_buf_resume_from  ctx->buf += boffset\n"
  bt 3
  continue
end
break sendf.c:1343
commands
  silent
  printf "\n[W] sendf.c:1343 cr_buf_resume_from  ctx->blen -= boffset\n"
  continue
end
break sendf.c:1300
commands
  silent
  printf "\n[W] sendf.c:1300 cr_buf_read  ctx->index += nread   index(before)=%lu nread=%lu blen(field)=%lu\n", ctx->index, nread, ctx->blen
  continue
end
break sendf.c:1298
commands
  silent
  printf "\n[C] sendf.c:1298 cr_buf_read  memcpy(buf, ctx->buf + ctx->index, nread)   ctx->buf=%p index=%lu nread=%lu ctx->blen=%lu\n", ctx->buf, ctx->index, nread, ctx->blen
  continue
end

run /tmp/poc
bt 8
quit
