import 'package:flutter/material.dart';

class MobileWebContainer extends StatelessWidget {
  final Widget child;
  final double maxWidth;

  const MobileWebContainer({
    super.key,
    required this.child,
    this.maxWidth = 500,
  });

  @override
  Widget build(BuildContext context) {
    return SizedBox.expand(
      child: Center(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: maxWidth),
          child: SizedBox.expand(
            child: child,
          ),
        ),
      ),
    );
  }
}
